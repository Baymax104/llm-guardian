"""当前用户资料端点（信息 / 菜单 / 权限 / 密码 / 个人资料与头像）。"""

from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, File, Request, UploadFile
from pydantic import ValidationError as PydanticValidationError
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.core.exceptions import ValidationError
from app.schemas.base import Success
from app.schemas.users import ProfileUpdate, UpdatePassword
from app.services.auth_service import AuthService
from app.services.password_service import PasswordPolicyService
from app.services.upload_service import UploadService

router = APIRouter()


def _form_str_or_none(form, key: str) -> str | None:
    """Read a text field from multipart form data, treating blanks as None."""
    value = form.get(key)
    if not isinstance(value, str):
        return None
    trimmed = value.strip()
    return trimmed or None


def _build_profile_update(data: dict) -> ProfileUpdate:
    try:
        return ProfileUpdate.model_validate(data)
    except PydanticValidationError as exc:
        errors = exc.errors()
        message = errors[0].get("msg") if errors else "数据验证失败"
        raise ValidationError(str(message)) from exc


@router.get("/userinfo", summary="查看用户信息")
@inject
async def get_userinfo(
    current_user: Annotated[User, Depends(get_current_user)],
    auth_service: Annotated[AuthService, Depends(Provide[Container.auth_service])],
):
    return Success(data=await auth_service.get_current_user_info(current_user))


@router.get("/usermenu", summary="查看用户菜单")
@inject
async def get_user_menu(
    current_user: Annotated[User, Depends(get_current_user)],
    auth_service: Annotated[AuthService, Depends(Provide[Container.auth_service])],
):
    return Success(data=await auth_service.get_current_user_menu(current_user))


@router.get("/userapi", summary="查看用户API")
@inject
async def get_user_api(
    current_user: Annotated[User, Depends(get_current_user)],
    auth_service: Annotated[AuthService, Depends(Provide[Container.auth_service])],
):
    return Success(data=await auth_service.get_current_user_api_permissions(current_user))


@router.get("/password_policy", summary="查看密码策略")
@inject
async def get_runtime_password_policy(
    _current_user: Annotated[User, Depends(get_current_user)],
    password_policy_service: Annotated[PasswordPolicyService, Depends(Provide[Container.password_policy_service])],
):
    return Success(data=password_policy_service.get_policy())


@router.post("/update_password", summary="修改密码")
@inject
async def update_user_password(
    req_in: UpdatePassword,
    current_user: Annotated[User, Depends(get_current_user)],
    auth_service: Annotated[AuthService, Depends(Provide[Container.auth_service])],
):
    await auth_service.update_current_user_password(current_user, req_in)
    return Success(msg="修改成功")


@router.post("/update_profile", summary="更新个人信息")
@inject
async def update_user_profile(
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    auth_service: Annotated[AuthService, Depends(Provide[Container.auth_service])],
    upload_service: Annotated[UploadService, Depends(Provide[Container.upload_service])],
):
    """Update the current user's profile.

    Accepts either JSON (avatar handled via the `avatar` URL) or multipart form-data
    (avatar handled via `avatar_mode` + `avatar_file`, matching the deferred-upload flow).
    """
    content_type = request.headers.get("content-type", "")
    if content_type.startswith("multipart/form-data"):
        form = await request.form()
        profile_data: dict = {
            "nickname": _form_str_or_none(form, "nickname"),
            "email": _form_str_or_none(form, "email"),
            "phone": _form_str_or_none(form, "phone"),
        }
        avatar_mode = (str(form.get("avatar_mode") or "keep")).strip().lower()
        if avatar_mode == "replace":
            avatar_file = form.get("avatar_file")
            if not isinstance(avatar_file, StarletteUploadFile):
                raise ValidationError("请选择要上传的头像文件")
            upload_result = await upload_service.upload_avatar(avatar_file)
            profile_data["avatar"] = upload_result["url"]
        elif avatar_mode == "remove":
            profile_data["avatar"] = ""
        # avatar_mode == "keep": leave avatar untouched
        payload = _build_profile_update(profile_data)
    else:
        payload = _build_profile_update(await request.json())

    await auth_service.update_current_user_profile(current_user, payload)
    return Success(msg="个人信息更新成功")


@router.post("/upload_avatar", summary="上传头像")
@inject
async def upload_avatar(
    _current_user: Annotated[User, Depends(get_current_user)],
    upload_service: Annotated[UploadService, Depends(Provide[Container.upload_service])],
    file: UploadFile = File(...),
):
    return Success(data=await upload_service.upload_avatar(file))
