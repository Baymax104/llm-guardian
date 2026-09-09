from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query

from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.schemas.base import Success
from app.schemas.safety import ApiKeyCreate
from app.services.api_key_service import ApiKeyService

router = APIRouter()


@router.get("/list", summary="查看API Key列表")
@inject
async def list_api_keys(
    current_user: Annotated[User, Depends(get_current_user)],
    api_key_service: Annotated[ApiKeyService, Depends(Provide[Container.api_key_service])],
):
    return Success(data=await api_key_service.list_api_keys(current_user))


@router.post("/create", summary="创建API Key")
@inject
async def create_api_key(
    payload: ApiKeyCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    api_key_service: Annotated[ApiKeyService, Depends(Provide[Container.api_key_service])],
):
    return Success(data=await api_key_service.create_api_key(payload, user=current_user), msg="创建成功")


@router.delete("/delete", summary="删除API Key")
@inject
async def delete_api_key(
    current_user: Annotated[User, Depends(get_current_user)],
    api_key_service: Annotated[ApiKeyService, Depends(Provide[Container.api_key_service])],
    key_id: int = Query(..., description="密钥ID"),
):
    await api_key_service.delete_api_key(key_id, user=current_user)
    return Success(msg="删除成功")
