from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query

from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.schemas.base import Success
from app.schemas.safety import ProxyBindingsUpdate, ProxyCreate, ProxyStatusUpdate, ProxyUpdate
from app.services.proxy_admin_service import ProxyAdminService

router = APIRouter()


@router.get("/list", summary="查看代理列表")
@inject
async def list_proxies(
    current_user: Annotated[User, Depends(get_current_user)],
    proxy_admin_service: Annotated[ProxyAdminService, Depends(Provide[Container.proxy_admin_service])],
):
    return Success(data=await proxy_admin_service.list_proxies(current_user))


@router.post("/create", summary="创建代理")
@inject
async def create_proxy(
    payload: ProxyCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    proxy_admin_service: Annotated[ProxyAdminService, Depends(Provide[Container.proxy_admin_service])],
):
    await proxy_admin_service.create_proxy(payload, user=current_user)
    return Success(msg="创建成功")


@router.post("/update", summary="更新代理")
@inject
async def update_proxy(
    payload: ProxyUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    proxy_admin_service: Annotated[ProxyAdminService, Depends(Provide[Container.proxy_admin_service])],
):
    await proxy_admin_service.update_proxy(payload, user=current_user)
    return Success(msg="更新成功")


@router.post("/status", summary="更新代理启停状态")
@inject
async def update_proxy_status(
    payload: ProxyStatusUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    proxy_admin_service: Annotated[ProxyAdminService, Depends(Provide[Container.proxy_admin_service])],
):
    await proxy_admin_service.update_proxy_status(payload.proxy_id, payload.enabled, user=current_user)
    return Success(msg="更新成功")


@router.delete("/delete", summary="删除代理")
@inject
async def delete_proxy(
    current_user: Annotated[User, Depends(get_current_user)],
    proxy_admin_service: Annotated[ProxyAdminService, Depends(Provide[Container.proxy_admin_service])],
    proxy_id: int = Query(..., description="代理ID"),
):
    await proxy_admin_service.delete_proxy(proxy_id, user=current_user)
    return Success(msg="删除成功")


@router.get("/bindings", summary="查看代理规则绑定")
@inject
async def get_proxy_bindings(
    current_user: Annotated[User, Depends(get_current_user)],
    proxy_admin_service: Annotated[ProxyAdminService, Depends(Provide[Container.proxy_admin_service])],
    proxy_id: int = Query(..., description="代理ID"),
):
    return Success(data=await proxy_admin_service.get_proxy_bindings(proxy_id, user=current_user))


@router.post("/bindings", summary="保存代理规则绑定")
@inject
async def update_proxy_bindings(
    payload: ProxyBindingsUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    proxy_admin_service: Annotated[ProxyAdminService, Depends(Provide[Container.proxy_admin_service])],
):
    await proxy_admin_service.update_proxy_bindings(payload.proxy_id, payload.rule_ids, user=current_user)
    return Success(msg="保存成功")
