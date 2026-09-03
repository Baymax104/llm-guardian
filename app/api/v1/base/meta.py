"""应用元信息与平台概览只读端点。"""

from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends

from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.schemas.base import Success
from app.schemas.runtime_config import RuntimeConfig
from app.services.overview_service import OverviewService

router = APIRouter()


@router.get("/app_meta", summary="查看应用元信息", openapi_extra={"skip_api_catalog": True})
@inject
async def get_app_meta(
    runtime_config: Annotated[RuntimeConfig, Depends(Provide[Container.runtime_config])],
):
    return Success(data=runtime_config.application.model_dump())


@router.get("/overview", summary="查看管理台概览")
@inject
async def get_overview(
    _current_user: Annotated[User, Depends(get_current_user)],
    overview_service: Annotated[OverviewService, Depends(Provide[Container.overview_service])],
):
    return Success(data=await overview_service.get_platform_overview())
