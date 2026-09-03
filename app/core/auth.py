"""认证与权限控制类（容器托管的实例）。

``AuthControl`` / ``PermissionControl`` 从容器以 Singleton 提供：
- 白名单、限流参数读取注入的 ``RuntimeConfig.security``（引用读取，热更即时生效）
- 代理相关配置读取静态 ``settings``（TRUST_PROXY_*，启动后不变）

``app/core/dependency.py`` 负责从容器解析实例并导出 FastAPI 依赖别名。
"""

from __future__ import annotations

import time
from typing import Optional

import jwt
from fastapi import Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import AuthenticationError, AuthorizationError, RateLimitError
from app.models import User
from app.repositories.api_repository import ApiRepository
from app.repositories.rate_limit_repository import RateLimitRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.schemas.runtime_config import RuntimeConfig
from app.settings import settings
from app.utils.jwt_utils import decode_token

# Module-level bearer scheme: signature defaults are evaluated at def time and
# cannot reference instance attributes.
_BEARER_SCHEME = HTTPBearer(auto_error=False)


class AuthControl:
    """认证控制器（白名单 / 限流 / JWT 校验）。"""

    def __init__(
        self,
        runtime_config: RuntimeConfig,
        user_repository: UserRepository,
        rate_limit_repository: RateLimitRepository,
    ) -> None:
        self.runtime_config = runtime_config
        self.user_repository = user_repository
        self.rate_limit_repository = rate_limit_repository

    async def _clear_expired_data(self, current_time: int) -> None:
        """Clear expired rate-limit data."""
        await self.rate_limit_repository.clear_expired(current_time)

    async def enforce_rate_limit(self, key: str) -> None:
        """
        Enforce request rate limiting.
        :param key: Rate-limit bucket key.
        """
        security = self.runtime_config.security
        if not security.rate_limit_enabled:
            return

        current_time = int(time.time())
        max_requests = security.rate_limit_max_requests
        time_window = security.rate_limit_window_seconds
        bucket = current_time // time_window
        bucket_key = f"{key}:{bucket}"
        expires_at = (bucket + 2) * time_window

        entry, created = await self.rate_limit_repository.get_or_create_bucket(
            bucket_key,
            defaults={"count": 1, "expires_at": expires_at},
        )
        if not created:
            entry = await self.rate_limit_repository.increment_and_refresh(entry.id, expires_at)

        if entry.count > max_requests:
            raise RateLimitError("请求过于频繁，请稍后再试")

        if current_time % max(time_window, 30) == 0:
            await self._clear_expired_data(current_time)

    def check_ip_whitelist(self, client_ip: str) -> bool:
        """Return whether the IP is allowed. An empty allowlist means allow all."""
        whitelist = set(self.runtime_config.security.ip_whitelist_items)
        if not whitelist:
            return True
        return client_ip in whitelist

    def _get_client_ip(self, request: Optional[Request]) -> str:
        """Return the client IP address (proxy config is static settings)."""
        if not request or not request.client:
            return "0.0.0.0"

        direct_ip = request.client.host
        if not settings.TRUST_PROXY_HEADERS:
            return direct_ip
        trusted_proxy_ips = set(settings.trusted_proxy_ips)
        if trusted_proxy_ips and direct_ip not in trusted_proxy_ips:
            return direct_ip

        x_forwarded_for = request.headers.get("x-forwarded-for", "")
        if x_forwarded_for:
            client_ip = x_forwarded_for.split(",")[0].strip()
            if client_ip:
                return client_ip

        x_real_ip = request.headers.get("x-real-ip", "").strip()
        if x_real_ip:
            return x_real_ip

        return direct_ip

    def get_client_ip(self, request: Optional[Request]) -> str:
        return self._get_client_ip(request)

    def extract_bearer_token(self, authorization: str) -> str:
        if not authorization:
            raise AuthenticationError("缺少 Authorization 请求头")

        scheme, _, credentials = authorization.partition(" ")
        if scheme.lower() != "bearer" or not credentials:
            raise AuthenticationError("Authorization 请求头格式必须为 Bearer <token>")

        return credentials.strip()

    def _validate_access_token(self, token: str) -> dict:
        """
        Validate a JWT access token and return the decoded payload.
        :param token: JWT token.
        :return: Decoded payload.
        :raises AuthenticationError: Raised when the token is invalid.
        """
        try:
            decode_data = decode_token(token, expected_type="access")
            if not decode_data.get("user_id"):
                raise AuthenticationError("Token中缺少用户标识")
            if decode_data.get("session_version") is None:
                raise AuthenticationError("Token中缺少会话版本")
            return decode_data

        # Handle the most specific exceptions first, then the generic token error.
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("登录已过期")
        except jwt.InvalidAlgorithmError:
            raise AuthenticationError("无效的签名算法")
        except jwt.InvalidAudienceError:
            raise AuthenticationError("无效的Token受众")
        except jwt.InvalidIssuerError:
            raise AuthenticationError("无效的Token签发者")
        except jwt.InvalidTokenError:
            raise AuthenticationError("无效的Token")

    async def is_authed(
        self,
        request: Request,
        _credentials: HTTPAuthorizationCredentials | None = Security(_BEARER_SCHEME),
    ) -> User:
        """
        Main authentication entrypoint.
        :param request: Request object.
        :return: Authenticated user.
        """
        try:
            client_ip = self._get_client_ip(request)
            if not self.check_ip_whitelist(client_ip):
                raise AuthorizationError("IP地址未授权访问")

            if isinstance(_credentials, HTTPAuthorizationCredentials):
                token = self.extract_bearer_token(f"{_credentials.scheme} {_credentials.credentials}")
            elif isinstance(_credentials, str):
                token = self.extract_bearer_token(_credentials)
            else:
                # None（FastAPI 未解析到 Bearer）或绕过 FastAPI 的直接调用
                # （如 PermissionControl.has_permission 内部调用时未解析的 Security 默认值）：
                # 统一从请求头提取。
                authorization = request.headers.get("authorization", "")
                token = self.extract_bearer_token(authorization)

            payload = self._validate_access_token(token)
            user_id = int(payload["user_id"])
            session_version = int(payload["session_version"])

            user = await self.user_repository.get(user_id)
            if not user:
                raise AuthenticationError("用户不存在或已被删除")
            if not user.is_active:
                raise AuthorizationError("用户已被禁用")
            if user.session_version != session_version:
                raise AuthenticationError("登录状态已失效，请重新登录")

            await self.enforce_rate_limit(f"{client_ip}:{user_id}")
            request.state.current_user = user
            return user

        except (AuthenticationError, AuthorizationError, RateLimitError):
            raise
        except Exception as e:
            raise AuthenticationError(f"认证失败: {repr(e)}")


class PermissionControl:
    """Permission controller based on role-aggregated API permissions."""

    def __init__(self, role_repository: RoleRepository, api_repository: ApiRepository, auth_control: AuthControl) -> None:
        self.role_repository = role_repository
        self.api_repository = api_repository
        self.auth_control = auth_control

    def build_permission_code(self, request: Request) -> str:
        route = request.scope.get("route")
        route_path = getattr(route, "path_format", None) or request.url.path
        return f"{request.method.lower()}{route_path}"

    async def has_permission(self, request: Request) -> None:
        """
        Check API permissions after role aggregation.
        :param request: Request object.
        """
        current_user = await self.auth_control.is_authed(request)
        if current_user.is_superuser:
            return

        permission_bundle = await self.role_repository.list_permissions_for_user(current_user.id)
        permission_keys = set(await self.api_repository.list_permission_keys_by_ids(permission_bundle["api_ids"]))
        current_permission = self.build_permission_code(request)
        if current_permission in permission_keys:
            return

        raise AuthorizationError(f"权限不足 - 方法:{request.method} 路径:{getattr(request.scope.get('route'), 'path_format', request.url.path)}")

    async def check_permission_by_code(self, current_user: User, permission_code: str) -> bool:
        if current_user.is_superuser:
            return True

        permission_bundle = await self.role_repository.list_permissions_for_user(current_user.id)
        permission_keys = set(await self.api_repository.list_permission_keys_by_ids(permission_bundle["api_ids"]))
        return permission_code in permission_keys
