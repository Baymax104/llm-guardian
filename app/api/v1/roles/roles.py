from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query

from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.schemas.base import Success, SuccessExtra
from app.schemas.roles import RoleCreate, RoleUpdate
from app.services.role_admin_service import RoleAdminService

router = APIRouter()


@router.get("/list", summary="查看角色列表")
@inject
async def list_role(
    role_admin_service: Annotated[RoleAdminService, Depends(Provide[Container.role_admin_service])],
    page: int = Query(1, description="页码"),
    page_size: int = Query(10, description="每页数量"),
    role_name: str = Query("", description="角色名称，用于查询"),
):
    return SuccessExtra(**(await role_admin_service.list_roles(page=page, page_size=page_size, role_name=role_name)))


@router.get("/get", summary="查看角色")
@inject
async def get_role(
    role_admin_service: Annotated[RoleAdminService, Depends(Provide[Container.role_admin_service])],
    role_id: int = Query(..., description="角色ID"),
):
    return Success(data=await role_admin_service.get_role_detail(role_id))


@router.get("/permission_options", summary="获取角色权限选项")
@inject
async def get_permission_options(
    role_admin_service: Annotated[RoleAdminService, Depends(Provide[Container.role_admin_service])],
):
    return Success(data=await role_admin_service.get_permission_options())


@router.post("/create", summary="创建角色")
@inject
async def create_role(
    role_in: RoleCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    role_admin_service: Annotated[RoleAdminService, Depends(Provide[Container.role_admin_service])],
):
    await role_admin_service.create_role(role_in, actor=current_user)
    return Success(msg="创建成功")


@router.post("/update", summary="更新角色")
@inject
async def update_role(
    role_in: RoleUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    role_admin_service: Annotated[RoleAdminService, Depends(Provide[Container.role_admin_service])],
):
    await role_admin_service.update_role(role_in, actor=current_user)
    return Success(msg="更新成功")


@router.delete("/delete", summary="删除角色")
@inject
async def delete_role(
    current_user: Annotated[User, Depends(get_current_user)],
    role_admin_service: Annotated[RoleAdminService, Depends(Provide[Container.role_admin_service])],
    role_id: int = Query(..., description="角色ID"),
):
    await role_admin_service.delete_role(role_id, actor=current_user)
    return Success(msg="删除成功")
