from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query

from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.schemas.base import Success
from app.schemas.safety import SafetyRuleCreate, SafetyRuleStatusUpdate, SafetyRuleUpdate
from app.services.safety_rule_service import SafetyRuleService

router = APIRouter()


@router.get("/list", summary="查看安全规则列表")
@inject
async def list_rules(
    current_user: Annotated[User, Depends(get_current_user)],
    safety_rule_service: Annotated[SafetyRuleService, Depends(Provide[Container.safety_rule_service])],
):
    return Success(data=await safety_rule_service.list_rules(current_user))


@router.post("/create", summary="创建安全规则")
@inject
async def create_rule(
    payload: SafetyRuleCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    safety_rule_service: Annotated[SafetyRuleService, Depends(Provide[Container.safety_rule_service])],
):
    await safety_rule_service.create_rule(payload, user=current_user)
    return Success(msg="创建成功")


@router.post("/update", summary="更新安全规则")
@inject
async def update_rule(
    payload: SafetyRuleUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    safety_rule_service: Annotated[SafetyRuleService, Depends(Provide[Container.safety_rule_service])],
):
    await safety_rule_service.update_rule(payload, user=current_user)
    return Success(msg="更新成功")


@router.post("/status", summary="更新安全规则启停状态")
@inject
async def update_rule_status(
    payload: SafetyRuleStatusUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    safety_rule_service: Annotated[SafetyRuleService, Depends(Provide[Container.safety_rule_service])],
):
    await safety_rule_service.update_rule_status(payload.rule_id, payload.enabled, user=current_user)
    return Success(msg="更新成功")


@router.delete("/delete", summary="删除安全规则")
@inject
async def delete_rule(
    current_user: Annotated[User, Depends(get_current_user)],
    safety_rule_service: Annotated[SafetyRuleService, Depends(Provide[Container.safety_rule_service])],
    rule_id: int = Query(..., description="规则ID"),
):
    await safety_rule_service.delete_rule(rule_id, user=current_user)
    return Success(msg="删除成功")
