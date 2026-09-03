from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query

from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.schemas.base import Success, SuccessExtra
from app.schemas.users import ResetPasswordRequest, UserCreate, UserUpdate
from app.services.user_admin_service import UserAdminService

router = APIRouter()


@router.get("/list", summary="查看用户列表")
@inject
async def list_user(
    user_admin_service: Annotated[UserAdminService, Depends(Provide[Container.user_admin_service])],
    page: int = Query(1, description="页码"),
    page_size: int = Query(10, description="每页数量"),
    username: str = Query("", description="用户名称，用于搜索"),
    nickname: str = Query("", description="昵称，用于搜索"),
    email: str = Query("", description="邮箱地址"),
):
    result = await user_admin_service.list_users(
        page=page,
        page_size=page_size,
        username=username,
        nickname=nickname,
        email=email,
    )
    return SuccessExtra(**result)


@router.get("/get", summary="查看用户")
@inject
async def get_user(
    user_admin_service: Annotated[UserAdminService, Depends(Provide[Container.user_admin_service])],
    user_id: int = Query(..., description="用户ID"),
):
    return Success(data=await user_admin_service.get_user_detail(user_id))


@router.post("/create", summary="创建用户")
@inject
async def create_user(
    user_in: UserCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    user_admin_service: Annotated[UserAdminService, Depends(Provide[Container.user_admin_service])],
):
    await user_admin_service.create_user(user_in, actor=current_user)
    return Success(msg="创建成功")


@router.post("/update", summary="更新用户")
@inject
async def update_user(
    user_in: UserUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    user_admin_service: Annotated[UserAdminService, Depends(Provide[Container.user_admin_service])],
):
    await user_admin_service.update_user(user_in, actor=current_user)
    return Success(msg="更新成功")


@router.delete("/delete", summary="删除用户")
@inject
async def delete_user(
    current_user: Annotated[User, Depends(get_current_user)],
    user_admin_service: Annotated[UserAdminService, Depends(Provide[Container.user_admin_service])],
    user_id: int = Query(..., description="用户ID"),
):
    await user_admin_service.delete_user(user_id=user_id, actor=current_user)
    return Success(msg="删除成功")


@router.post("/reset_password", summary="重置密码")
@inject
async def reset_password(
    payload: ResetPasswordRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    user_admin_service: Annotated[UserAdminService, Depends(Provide[Container.user_admin_service])],
):
    await user_admin_service.reset_user_password(payload, actor=current_user)
    return Success(msg="密码更新成功")
