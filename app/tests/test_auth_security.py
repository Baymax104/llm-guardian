import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import jwt
from fastapi import FastAPI
from fastapi.responses import Response
from starlette.requests import Request

from app.core.container import Container
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.audit_capture import (
    build_request_log,
    collect_request_args,
    extract_response_body,
    redact_sensitive_data,
)
from app.core.middlewares import HttpAuditLogMiddleware
from app.settings import settings
from app.utils.jwt_utils import JWT_TOKEN_AUDIENCE, JWT_TOKEN_ISSUER, create_access_token, create_refresh_token

container = Container()
auth_service = container.auth_service()
auth_control = container.auth_control()
permission_control = container.permission_control()


class DummyUser:
    def __init__(
        self,
        *,
        user_id: int = 1,
        session_version: int = 0,
        is_active: bool = True,
        is_superuser: bool = True,
        refresh_token_jti: str | None = None,
    ) -> None:
        self.id = user_id
        self.username = "admin"
        self.is_superuser = is_superuser
        self.is_active = is_active
        self.session_version = session_version
        self.refresh_token_jti = refresh_token_jti

    async def save(self, *args, **kwargs) -> None:
        return None


def make_request() -> Request:
    return make_route_request()


def make_route_request(
    *,
    method: str = "GET",
    path: str = "/api/v1/base/userinfo",
    path_format: str | None = None,
    headers: list[tuple[bytes, bytes]] | None = None,
    client: tuple[str, int] = ("127.0.0.1", 12345),
) -> Request:
    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "query_string": b"",
        "headers": headers or [],
        "client": client,
        "route": SimpleNamespace(path_format=path_format or path),
    }
    return Request(scope, receive)


class AuthServiceRefreshTokenTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_refresh_token_round_trip_succeeds(self) -> None:
        user = DummyUser(session_version=3, refresh_token_jti="refresh-jti-1")
        refresh_token = create_refresh_token(
            user_id=user.id,
            session_version=user.session_version,
            refresh_token_jti=user.refresh_token_jti,
        )

        with patch.object(auth_service.user_repository, "get", new=AsyncMock(return_value=user)):
            tokens = await auth_service.refresh_access_token(refresh_token)

        self.assertIn("access_token", tokens)
        self.assertIn("refresh_token", tokens)

    async def test_refresh_token_rejected_after_session_version_change(self) -> None:
        user = DummyUser(session_version=4, refresh_token_jti="refresh-jti-2")
        stale_refresh_token = create_refresh_token(
            user_id=user.id,
            session_version=3,
            refresh_token_jti=user.refresh_token_jti,
        )

        with patch.object(auth_service.user_repository, "get", new=AsyncMock(return_value=user)):
            with self.assertRaisesRegex(AuthenticationError, "登录状态已失效"):
                await auth_service.refresh_access_token(stale_refresh_token)

    async def test_refresh_token_is_single_use_after_rotation(self) -> None:
        user = DummyUser(session_version=3, refresh_token_jti="refresh-jti-3")
        stale_refresh_token = create_refresh_token(
            user_id=user.id,
            session_version=user.session_version,
            refresh_token_jti=user.refresh_token_jti,
        )

        with patch.object(auth_service.user_repository, "get", new=AsyncMock(return_value=user)):
            refreshed_tokens = await auth_service.refresh_access_token(stale_refresh_token)

            self.assertNotEqual(user.refresh_token_jti, "refresh-jti-3")
            self.assertIn("refresh_token", refreshed_tokens)

            with self.assertRaisesRegex(AuthenticationError, "刷新令牌已失效"):
                await auth_service.refresh_access_token(stale_refresh_token)

    async def test_get_current_user_menu_for_normal_user_excludes_admin_pages(self) -> None:
        user = DummyUser(is_superuser=False)

        with patch.object(
            auth_service.role_repository,
            "list_permissions_for_user",
            new=AsyncMock(return_value={"menu_paths": ["/", "/proxies"], "api_ids": []}),
        ):
            menu = await auth_service.get_current_user_menu(user)

        # 1.2 起普通用户首页为一级仪表盘 /；系统管理页不出现
        top_paths = [item["path"] for item in menu]
        self.assertIn("/", top_paths)
        self.assertNotIn("/system", top_paths)
        self.assertNotIn("/dashboard", top_paths)

    async def test_get_current_user_menu_for_superuser_keeps_admin_pages(self) -> None:
        user = DummyUser(is_superuser=True)

        menu = await auth_service.get_current_user_menu(user)

        top_paths = [item["path"] for item in menu]
        self.assertIn("/", top_paths)
        self.assertIn("/system", top_paths)
        # 系统概览（原工作台）保留在系统管理下
        system_group = next(item for item in menu if item["path"] == "/system")
        self.assertIn("/dashboard", [child["path"] for child in system_group["children"]])

    async def test_get_current_user_api_permissions_for_role_user_uses_role_bindings(self) -> None:
        user = DummyUser(is_superuser=False)

        with (
            patch.object(
                auth_service.role_repository,
                "list_permissions_for_user",
                new=AsyncMock(return_value={"menu_paths": ["/dashboard"], "api_ids": [1, 2]}),
            ),
            patch.object(
                auth_service.api_repository,
                "list_permission_keys_by_ids",
                new=AsyncMock(return_value=["get/api/v1/user/list", "post/api/v1/role/create"]),
            ),
        ):
            permissions = await auth_service.get_current_user_api_permissions(user)

        self.assertEqual(permissions, ["get/api/v1/user/list", "post/api/v1/role/create"])

    async def test_get_current_user_info_hides_session_internal_fields(self) -> None:
        class DummyUserWithProfile(DummyUser):
            async def to_dict(self, **kwargs):
                exclude_fields = set(kwargs.get("exclude_fields") or [])
                payload = {
                    "id": self.id,
                    "username": self.username,
                    "session_version": self.session_version,
                    "refresh_token_jti": self.refresh_token_jti,
                    "email": "hidden@example.com",
                }
                return {key: value for key, value in payload.items() if key not in exclude_fields}

        user = DummyUserWithProfile(session_version=3, refresh_token_jti="hidden-jti")

        profile = await auth_service.get_current_user_info(user)

        self.assertNotIn("session_version", profile)
        self.assertNotIn("refresh_token_jti", profile)


class AuthControlSecurityTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_access_token_uses_fixed_audience_and_issuer(self) -> None:
        token = create_access_token(
            user_id=1,
            username="admin",
            is_superuser=True,
            session_version=1,
        )

        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"verify_signature": False, "verify_exp": False},
        )

        self.assertEqual(payload["aud"], JWT_TOKEN_AUDIENCE)
        self.assertEqual(payload["iss"], JWT_TOKEN_ISSUER)

    async def test_dev_token_is_not_accepted(self) -> None:
        request = make_request()

        with self.assertRaisesRegex(AuthenticationError, "无效的Token"):
            await auth_control.is_authed(request, "Bearer dev")

    async def test_access_token_requires_matching_session_version(self) -> None:
        request = make_request()
        user = DummyUser(session_version=2)
        access_token = create_access_token(
            user_id=user.id,
            username=user.username,
            is_superuser=user.is_superuser,
            session_version=1,
        )

        with patch.object(auth_control.user_repository, "get", new=AsyncMock(return_value=user)):
            with self.assertRaisesRegex(AuthenticationError, "登录状态已失效"):
                await auth_control.is_authed(request, f"Bearer {access_token}")

    async def test_permission_control_allows_api_granted_by_role(self) -> None:
        user = DummyUser(is_superuser=False)
        access_token = create_access_token(
            user_id=user.id,
            username=user.username,
            is_superuser=user.is_superuser,
            session_version=user.session_version,
        )
        request = make_route_request(
            path="/api/v1/user/list",
            headers=[(b"authorization", f"Bearer {access_token}".encode())],
        )

        with (
            patch.object(auth_control.user_repository, "get", new=AsyncMock(return_value=user)),
            patch.object(auth_control, "enforce_rate_limit", new=AsyncMock()),
            patch.object(
                permission_control.role_repository,
                "list_permissions_for_user",
                new=AsyncMock(return_value={"menu_paths": ["/system/users"], "api_ids": [1]}),
            ),
            patch.object(
                permission_control.api_repository,
                "list_permission_keys_by_ids",
                new=AsyncMock(return_value=["get/api/v1/user/list"]),
            ),
        ):
            await permission_control.has_permission(request)

    async def test_permission_control_rejects_missing_api_grant(self) -> None:
        user = DummyUser(is_superuser=False)
        access_token = create_access_token(
            user_id=user.id,
            username=user.username,
            is_superuser=user.is_superuser,
            session_version=user.session_version,
        )
        request = make_route_request(
            path="/api/v1/user/list",
            headers=[(b"authorization", f"Bearer {access_token}".encode())],
        )

        with (
            patch.object(auth_control.user_repository, "get", new=AsyncMock(return_value=user)),
            patch.object(auth_control, "enforce_rate_limit", new=AsyncMock()),
            patch.object(
                permission_control.role_repository,
                "list_permissions_for_user",
                new=AsyncMock(return_value={"menu_paths": ["/dashboard"], "api_ids": []}),
            ),
            patch.object(
                permission_control.api_repository,
                "list_permission_keys_by_ids",
                new=AsyncMock(return_value=[]),
            ),
        ):
            with self.assertRaisesRegex(AuthorizationError, "权限不足"):
                await permission_control.has_permission(request)

    async def test_trusted_proxy_header_uses_original_client_ip(self) -> None:
        request = make_route_request(
            headers=[(b"x-forwarded-for", b"203.0.113.10, 10.0.0.1")],
            client=("10.0.0.1", 12345),
        )

        with (
            patch.object(settings, "TRUST_PROXY_HEADERS", True),
            patch.object(type(settings), "trusted_proxy_ips", ["10.0.0.1"]),
        ):
            self.assertEqual(auth_control.get_client_ip(request), "203.0.113.10")

    async def test_untrusted_proxy_header_is_ignored(self) -> None:
        request = make_route_request(
            headers=[(b"x-forwarded-for", b"203.0.113.10, 10.0.0.2")],
            client=("198.51.100.7", 12345),
        )

        with (
            patch.object(settings, "TRUST_PROXY_HEADERS", True),
            patch.object(type(settings), "trusted_proxy_ips", ["10.0.0.1"]),
        ):
            self.assertEqual(auth_control.get_client_ip(request), "198.51.100.7")


class AuditLogMiddlewareSecurityTestCase(unittest.TestCase):
    def test_sensitive_fields_are_redacted(self) -> None:
        payload = {
            "old_password": "OldPass1!",
            "new_password": "NewPass1!",
            "access_token": "secret-access-token",
            "profile": {"refresh_token": "secret-refresh-token"},
        }

        self.assertEqual(
            redact_sensitive_data(payload),
            {
                "old_password": "***REDACTED***",
                "new_password": "***REDACTED***",
                "access_token": "***REDACTED***",
                "profile": {"refresh_token": "***REDACTED***"},
            },
        )

    def test_request_body_parser_extracts_password_fields_before_redaction(self) -> None:
        async def receive():
            return {
                "type": "http.request",
                "body": json.dumps({"old_password": "OldPass1!", "new_password": "NewPass1!"}).encode(),
                "more_body": False,
            }

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/base/update_password",
            "query_string": b"",
            "headers": [(b"content-type", b"application/json")],
            "client": ("127.0.0.1", 12345),
        }
        request = Request(scope, receive)

        parsed_args = __import__("asyncio").run(collect_request_args(request))
        redacted_args = redact_sensitive_data(parsed_args)

        self.assertEqual(redacted_args["old_password"], "***REDACTED***")
        self.assertEqual(redacted_args["new_password"], "***REDACTED***")

    def test_request_log_uses_declared_route_summary(self) -> None:
        app = FastAPI()

        @app.get("/healthz", summary="健康检查")
        async def healthz():
            return {"status": "ok"}

        request = make_route_request(path="/healthz")
        request.scope["app"] = app

        data = __import__("asyncio").run(build_request_log(request, Response(status_code=200)))

        self.assertEqual(data["summary"], "健康检查")

    def test_request_log_rejects_missing_route_summary(self) -> None:
        app = FastAPI()

        @app.get("/missing-summary")
        async def missing_summary():
            return {"status": "ok"}

        request = make_route_request(path="/missing-summary")
        request.scope["app"] = app

        with self.assertRaisesRegex(ValueError, "must declare summary"):
            __import__("asyncio").run(build_request_log(request, Response(status_code=200)))

    def test_streaming_response_bodies_are_skipped(self) -> None:
        class StreamingResponseStub:
            headers = {"content-type": "text/plain"}

        data = __import__("asyncio").run(extract_response_body(StreamingResponseStub()))

        self.assertEqual(data, {"truncated": True, "message": "Streaming response skipped"})


if __name__ == "__main__":
    unittest.main()
