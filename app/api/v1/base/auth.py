"""认证 token 端点（登录 / 刷新 / 注销）与 refresh-token cookie 辅助。"""

from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Cookie, Depends, Request, Response

from app.core.auth import AuthControl
from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.core.exceptions import AuthenticationError
from app.schemas.base import Success
from app.schemas.login import CredentialsSchema
from app.services.auth_service import AuthService
from app.settings import settings

router = APIRouter()


def set_refresh_token_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        httponly=True,
        secure=settings.refresh_token_cookie_secure,
        samesite=settings.REFRESH_TOKEN_COOKIE_SAMESITE,
        path="/api",
    )


def clear_refresh_token_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        path="/api",
    )


def build_public_token_payload(payload: dict) -> dict:
    return {key: value for key, value in payload.items() if key != "refresh_token"}


@router.post("/access_token", summary="获取token")
@inject
async def login_access_token(
    credentials: CredentialsSchema,
    request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(Provide[Container.auth_service])],
    auth_control: Annotated[AuthControl, Depends(Provide[Container.auth_control])],
):
    client_ip = auth_control.get_client_ip(request)
    await auth_control.enforce_rate_limit(f"login:{client_ip}:{credentials.username}")
    payload = await auth_service.login(credentials)
    set_refresh_token_cookie(response, payload["refresh_token"])
    return Success(data=build_public_token_payload(payload))


@router.post("/refresh_token", summary="刷新访问令牌")
@inject
async def refresh_token(
    raw_request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(Provide[Container.auth_service])],
    auth_control: Annotated[AuthControl, Depends(Provide[Container.auth_control])],
    refresh_token_cookie: str | None = Cookie(default=None, alias=settings.REFRESH_TOKEN_COOKIE_NAME),
):
    client_ip = auth_control.get_client_ip(raw_request)
    await auth_control.enforce_rate_limit(f"refresh:{client_ip}")
    if not refresh_token_cookie:
        raise AuthenticationError("缺少刷新令牌")

    payload = await auth_service.refresh_access_token(refresh_token_cookie)
    set_refresh_token_cookie(response, payload["refresh_token"])
    return Success(data=build_public_token_payload(payload))


@router.post("/logout", summary="用户注销")
@inject
async def logout(
    response: Response,
    current_user: Annotated[User, Depends(get_current_user)],
    auth_service: Annotated[AuthService, Depends(Provide[Container.auth_service])],
):
    await auth_service.logout(current_user)
    clear_refresh_token_cookie(response)
    return Success(msg="注销成功")
