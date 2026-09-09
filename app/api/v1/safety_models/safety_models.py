from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query

from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.schemas.base import Success
from app.schemas.safety import SafetyModelCreate, SafetyModelUpdate
from app.services.safety_model_service import SafetyModelService

router = APIRouter()


@router.get("/list", summary="查看安全模型列表")
@inject
async def list_models(
    current_user: Annotated[User, Depends(get_current_user)],
    safety_model_service: Annotated[SafetyModelService, Depends(Provide[Container.safety_model_service])],
):
    return Success(data=await safety_model_service.list_models(current_user))


@router.post("/create", summary="创建安全模型")
@inject
async def create_model(
    payload: SafetyModelCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    safety_model_service: Annotated[SafetyModelService, Depends(Provide[Container.safety_model_service])],
):
    await safety_model_service.create_model(payload, user=current_user)
    return Success(msg="创建成功")


@router.post("/update", summary="更新安全模型")
@inject
async def update_model(
    payload: SafetyModelUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    safety_model_service: Annotated[SafetyModelService, Depends(Provide[Container.safety_model_service])],
):
    await safety_model_service.update_model(payload, user=current_user)
    return Success(msg="更新成功")


@router.delete("/delete", summary="删除安全模型")
@inject
async def delete_model(
    current_user: Annotated[User, Depends(get_current_user)],
    safety_model_service: Annotated[SafetyModelService, Depends(Provide[Container.safety_model_service])],
    model_id: int = Query(..., description="安全模型ID"),
):
    await safety_model_service.delete_model(model_id, user=current_user)
    return Success(msg="删除成功")
