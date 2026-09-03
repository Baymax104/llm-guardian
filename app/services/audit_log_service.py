from __future__ import annotations

import base64
import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from tortoise.expressions import Q

from app.core.exceptions import InvalidParameterError, RecordNotFoundError
from app.repositories.audit_log_repository import AuditLogRepository

EXPORT_DIR = Path("./exports/auditlogs")

# CSV 列显示名映射（导出展示语义，属业务编排）。
EXPORT_FIELD_NAMES_MAP = {
    "ID": "id",
    "用户ID": "user_id",
    "用户名": "username",
    "功能模块": "module",
    "请求描述": "summary",
    "请求方法": "method",
    "请求路径": "path",
    "状态码": "status",
    "响应时间(ms)": "response_time",
    "IP地址": "ip_address",
    "操作类型": "operation_type",
    "日志级别": "log_level",
    "创建时间": "created_at",
    "更新时间": "updated_at",
}

logger = logging.getLogger(__name__)


class AuditLogService:
    """审计日志业务编排（游标分页、软删、统计、CSV 导出）。"""

    def __init__(self, audit_log_repository: AuditLogRepository) -> None:
        self.audit_log_repository = audit_log_repository

    # ------------------------------------------------------------------
    # 游标协议（base64 + json，与既有前端游标兼容）
    # ------------------------------------------------------------------

    @staticmethod
    def encode_cursor(created_at, log_id: int) -> str:
        created_at_value = created_at if isinstance(created_at, str) else created_at.isoformat()
        payload = json.dumps({"created_at": created_at_value, "id": log_id}, separators=(",", ":"))
        return base64.urlsafe_b64encode(payload.encode("utf-8")).decode("utf-8")

    @staticmethod
    def decode_cursor(cursor: str) -> tuple[datetime, int]:
        try:
            payload = base64.urlsafe_b64decode(cursor.encode("utf-8")).decode("utf-8")
            parsed = json.loads(payload)
            return datetime.fromisoformat(parsed["created_at"]), int(parsed["id"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            raise InvalidParameterError("无效的分页游标") from None

    # ------------------------------------------------------------------
    # 读路径
    # ------------------------------------------------------------------

    async def list_logs(
        self,
        *,
        page_size: int,
        cursor: str | None = None,
        username: str = "",
        module: str = "",
        method: str = "",
        summary: str = "",
        status: int | None = None,
        ip_address: str = "",
        operation_type: str = "",
        log_level: str = "",
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> dict:
        base_q = self.audit_log_repository.build_filter(
            username, module, method, summary, status, ip_address, operation_type, log_level, start_time, end_time
        )
        q = base_q
        if cursor:
            cursor_created_at, cursor_id = self.decode_cursor(cursor)
            q &= Q(created_at__lt=cursor_created_at) | (Q(created_at=cursor_created_at) & Q(id__lt=cursor_id))

        total, rows = await self.audit_log_repository.list_page(base_q, q, page_size)

        has_more = len(rows) > page_size
        data = rows[:page_size]
        next_cursor = self.encode_cursor(data[-1]["created_at"], data[-1]["id"]) if has_more and data else None

        return {
            "data": data,
            "total": total,
            "page_size": page_size,
            "has_more": has_more,
            "next_cursor": next_cursor,
        }

    async def get_log_detail(self, log_id: int) -> dict:
        detail = await self.audit_log_repository.get_detail(log_id)
        if detail is None:
            raise RecordNotFoundError("日志不存在")
        return detail

    async def get_statistics(self, days: int) -> dict[str, int]:
        return await self.audit_log_repository.get_statistics(days)

    # ------------------------------------------------------------------
    # 写路径（软删）
    # ------------------------------------------------------------------

    async def delete_log(self, log_id: int) -> None:
        if not await self.audit_log_repository.exists(log_id):
            raise RecordNotFoundError("日志不存在")
        await self.audit_log_repository.soft_delete(log_id)

    async def batch_delete_logs(self, log_ids: list[int]) -> int:
        if not log_ids:
            raise InvalidParameterError("请提供要删除的日志ID")
        return await self.audit_log_repository.batch_soft_delete(log_ids)

    async def clear_logs(self, days: int | None) -> int:
        return await self.audit_log_repository.clear(days)

    # ------------------------------------------------------------------
    # CSV 导出与下载
    # ------------------------------------------------------------------

    def prepare_export(self) -> str:
        """Generate the export file name (directory created lazily at write time)."""
        return f"auditlog_export_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"

    async def write_export_csv(
        self,
        start_time: datetime | None,
        end_time: datetime | None,
        filters: dict,
        export_path: str,
    ) -> None:
        """Background-task body: write matching logs to a CSV file."""
        filter_params = {
            "username": filters.get("username", ""),
            "module": filters.get("module", ""),
            "method": filters.get("method", ""),
            "summary": filters.get("summary", ""),
            "status": filters.get("status"),
            "ip_address": filters.get("ip_address", ""),
            "operation_type": filters.get("operation_type", ""),
            "log_level": filters.get("log_level", ""),
        }
        q = self.audit_log_repository.build_filter(**filter_params, start_time=start_time, end_time=end_time)
        logs = await self.audit_log_repository.list_for_export(q)

        export_dir = Path(export_path).parent
        export_dir.mkdir(parents=True, exist_ok=True)

        try:
            with open(export_path, "w", newline="", encoding="utf-8-sig") as f:
                fieldnames = list(EXPORT_FIELD_NAMES_MAP.keys())
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

                for log in logs:
                    row_data = {}
                    for display_name, field_name in EXPORT_FIELD_NAMES_MAP.items():
                        value = getattr(log, field_name)
                        if field_name in ("created_at", "updated_at") and value:
                            value = value.strftime("%Y-%m-%d %H:%M:%S")
                        row_data[display_name] = value
                    writer.writerow(row_data)
        except Exception as e:
            logger.error(f"Failed to export audit logs to CSV: {str(e)}")

    def resolve_download_path(self, filename: str) -> Path:
        """Validate the download file name and return its absolute-ish path."""
        if ".." in filename or "/" in filename or "\\" in filename:
            raise InvalidParameterError("无效的文件名")

        file_path = EXPORT_DIR / filename
        if not file_path.exists():
            raise RecordNotFoundError("文件不存在或已被删除")
        return file_path
