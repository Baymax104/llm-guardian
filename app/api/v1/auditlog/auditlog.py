from datetime import datetime
from pathlib import Path
from typing import Annotated, List, Optional

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, BackgroundTasks, Body, Depends, Path as FastAPIPath, Query
from fastapi.responses import FileResponse

from app.core.container import Container
from app.core.dependency import get_current_user
from app.models import User
from app.core.exceptions import AuthorizationError
from app.schemas import Success
from app.services.audit_log_service import AuditLogService

router = APIRouter()


def ensure_log_manager(current_user: Annotated[User, Depends(get_current_user)]) -> None:
    """删除/清空类操作仅超级管理员可执行（与既有行为一致）。"""
    if not current_user.is_superuser:
        raise AuthorizationError("权限不足，只有超级管理员可以管理日志")


@router.get("/list", summary="查看操作日志")
@inject
async def get_audit_log_list(
    audit_log_service: Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])],
    page_size: int = Query(100, description="每页数量", ge=1, le=200),
    cursor: Optional[str] = Query(None, description="游标，取上一页最后一条记录生成"),
    username: str = Query("", description="操作人名称"),
    module: str = Query("", description="功能模块"),
    method: str = Query("", description="请求方法"),
    summary: str = Query("", description="接口描述"),
    status: int = Query(None, description="状态码"),
    ip_address: str = Query("", description="IP地址"),
    operation_type: str = Query("", description="操作类型"),
    log_level: str = Query("", description="日志级别"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
):
    """Return a lightweight audit-log list using cursor pagination to reduce large-table query costs."""
    result = await audit_log_service.list_logs(
        page_size=page_size,
        cursor=cursor,
        username=username,
        module=module,
        method=method,
        summary=summary,
        status=status,
        ip_address=ip_address,
        operation_type=operation_type,
        log_level=log_level,
        start_time=start_time,
        end_time=end_time,
    )
    return Success(**result)


@router.get("/detail/{log_id}", summary="查看操作日志详情")
@inject
async def get_audit_log_detail(
    audit_log_service: Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])],
    log_id: int = FastAPIPath(..., description="日志ID"),
):
    """Return the details for a single audit log and fetch large fields on demand."""
    return Success(data=await audit_log_service.get_log_detail(log_id))


@router.delete("/delete/{log_id}", summary="删除操作日志")
@inject
async def delete_audit_log(
    audit_log_service: Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])],
    current_user: Annotated[User, Depends(get_current_user)],
    log_id: int = FastAPIPath(..., description="日志ID"),
):
    """Soft-delete the specified audit log."""
    ensure_log_manager(current_user)
    await audit_log_service.delete_log(log_id)
    return Success(msg="删除成功")


@router.delete("/batch_delete", summary="批量删除操作日志")
@inject
async def batch_delete_audit_logs(
    audit_log_service: Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])],
    current_user: Annotated[User, Depends(get_current_user)],
    log_ids: List[int] = Body(..., description="日志ID列表"),
):
    """Soft-delete the specified audit logs in batch."""
    ensure_log_manager(current_user)
    count = await audit_log_service.batch_delete_logs(log_ids)
    return Success(msg=f"成功删除{count}条日志")


@router.delete("/clear", summary="清空操作日志")
@inject
async def clear_audit_logs(
    audit_log_service: Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])],
    current_user: Annotated[User, Depends(get_current_user)],
    days: Optional[int] = Query(None, description="清除多少天前的日志，不提供则清除所有"),
):
    """Soft-delete all audit logs or only logs older than the specified number of days."""
    ensure_log_manager(current_user)
    count = await audit_log_service.clear_logs(days)
    return Success(msg=f"成功清除{count}条日志")


@router.post("/export", summary="导出操作日志")
@inject
async def export_audit_logs(
    audit_log_service: Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])],
    background_tasks: BackgroundTasks,
    current_user: Annotated[User, Depends(get_current_user)],
    username: str = Body("", description="操作人名称"),
    module: str = Body("", description="功能模块"),
    method: str = Body("", description="请求方法"),
    summary: str = Body("", description="接口描述"),
    status: Optional[int] = Body(None, description="状态码"),
    ip_address: str = Body("", description="IP地址"),
    operation_type: str = Body("", description="操作类型"),
    log_level: str = Body("", description="日志级别"),
    start_time: Optional[datetime] = Body(None, description="开始时间"),
    end_time: Optional[datetime] = Body(None, description="结束时间"),
):
    """Export audit logs to a CSV file (written asynchronously in a background task)."""
    export_file = audit_log_service.prepare_export()
    export_path = Path("./exports/auditlogs") / export_file

    filters = {
        "username": username,
        "module": module,
        "method": method,
        "summary": summary,
        "status": status,
        "ip_address": ip_address,
        "operation_type": operation_type,
        "log_level": log_level,
    }
    background_tasks.add_task(audit_log_service.write_export_csv, start_time, end_time, filters, str(export_path))

    return Success(msg=f"正在导出日志，文件将保存为 {export_file}")


@router.get("/download/{filename}", summary="下载导出的日志文件")
@inject
async def download_export_file(
    audit_log_service: Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])],
    current_user: Annotated[User, Depends(get_current_user)],
    filename: str = FastAPIPath(..., description="导出文件名"),
):
    """Download a previously exported audit-log file."""
    file_path = audit_log_service.resolve_download_path(filename)
    return FileResponse(path=str(file_path), filename=filename, media_type="text/csv")


@router.get("/statistics", summary="获取操作日志统计信息")
@inject
async def get_audit_log_statistics(
    audit_log_service: Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])],
    current_user: Annotated[User, Depends(get_current_user)],
    days: int = Query(7, description="统计最近几天的数据", ge=1, le=30),
):
    """Return audit-log statistics for the most recent N days."""
    return Success(data=await audit_log_service.get_statistics(days))
