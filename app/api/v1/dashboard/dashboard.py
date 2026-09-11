"""仪表盘 API：业务调用统计与调用明细（严格按当前用户隔离）。"""

from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query

from app.core.container import Container
from app.core.dependency import get_current_user
from app.schemas.base import Success
from app.services.dashboard_service import DashboardService

router = APIRouter()


@router.get("/stats", summary="获取仪表盘统计数据")
@inject
async def get_dashboard_stats(
    range: str = Query("7d", description="统计时间范围：24h / 7d / 30d"),
    current_user: Annotated[object, Depends(get_current_user)] = None,
    dashboard_service: Annotated[DashboardService, Depends(Provide[Container.dashboard_service])] = None,
) -> Success:
    """按时间范围返回 KPI、请求/拦截趋势与 Top 分布（仅当前用户数据）。"""
    result = await dashboard_service.get_stats(current_user.id, range)
    return Success(result)


@router.get("/logs", summary="获取调用明细分页列表")
@inject
async def get_dashboard_logs(
    page_size: int = Query(10, ge=1, le=50, description="每页条数"),
    cursor: str | None = Query(None, description="分页游标（首页不传）"),
    current_user: Annotated[object, Depends(get_current_user)] = None,
    dashboard_service: Annotated[DashboardService, Depends(Provide[Container.dashboard_service])] = None,
) -> Success:
    """分页返回当前用户的调用明细（时间倒序，cursor 翻页）。"""
    result = await dashboard_service.list_logs(
        user_id=current_user.id,
        page_size=page_size,
        cursor=cursor,
    )
    return Success(result)
