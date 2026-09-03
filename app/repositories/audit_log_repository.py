from __future__ import annotations

from datetime import datetime, timedelta

from tortoise.expressions import Q

from app.models import AuditLog
from app.repositories.base import BaseRepository

AUDIT_LOG_LIST_FIELDS = (
    "id",
    "user_id",
    "username",
    "module",
    "summary",
    "method",
    "path",
    "status",
    "response_time",
    "ip_address",
    "operation_type",
    "log_level",
    "created_at",
)

AUDIT_LOG_DETAIL_FIELDS = AUDIT_LOG_LIST_FIELDS + (
    "request_args",
    "response_body",
    "user_agent",
    "updated_at",
)


class AuditLogRepository(BaseRepository):
    """审计日志数据访问（查询构造、游标分页、软删、统计）。"""

    def __init__(self) -> None:
        super().__init__(model=AuditLog)

    def build_filter(
        self,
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
    ) -> Q:
        """Normalize all query conditions into a single reusable `Q` object (non-deleted only)."""
        q = Q(is_deleted=False)

        if username:
            q &= Q(username__icontains=username)
        if module:
            q &= Q(module__icontains=module)
        if method:
            q &= Q(method=method.upper())
        if summary:
            q &= Q(summary__icontains=summary)
        if ip_address:
            q &= Q(ip_address__icontains=ip_address)
        if operation_type:
            q &= Q(operation_type__icontains=operation_type)
        if log_level:
            q &= Q(log_level=log_level.lower())

        if status is not None:
            q &= Q(status=status)

        if start_time and end_time:
            q &= Q(created_at__range=[start_time, end_time])
        elif start_time:
            q &= Q(created_at__gte=start_time)
        elif end_time:
            q &= Q(created_at__lte=end_time)

        return q

    async def list_page(self, base_q: Q, page_q: Q, page_size: int) -> tuple[int, list[dict]]:
        """Return (total, rows) for cursor-based pagination (rows fetch page_size+1 for has_more)."""
        total = await self.model.filter(base_q).count()
        rows = (
            await self.model.filter(page_q).order_by("-created_at", "-id").limit(page_size + 1).values(*AUDIT_LOG_LIST_FIELDS)
        )
        return total, rows

    async def get_detail(self, log_id: int) -> dict | None:
        detail_rows = await self.model.filter(id=log_id, is_deleted=False).limit(1).values(*AUDIT_LOG_DETAIL_FIELDS)
        return detail_rows[0] if detail_rows else None

    async def exists(self, log_id: int) -> bool:
        return await self.model.filter(id=log_id).exists()

    async def soft_delete(self, log_id: int) -> None:
        await self.model.filter(id=log_id).update(is_deleted=True)

    async def batch_soft_delete(self, log_ids: list[int]) -> int:
        return await self.model.filter(id__in=log_ids).update(is_deleted=True)

    async def clear(self, days: int | None) -> int:
        """Soft-delete all logs, or only logs older than `days` days."""
        q = Q(is_deleted=False)
        if days:
            clear_date = datetime.now() - timedelta(days=days)
            q &= Q(created_at__lt=clear_date.strftime("%Y-%m-%d"))
        return await self.model.filter(q).update(is_deleted=True)

    async def get_statistics(self, days: int = 7) -> dict[str, int]:
        """Return per-day log counts for the most recent `days` days."""
        today = datetime.now().date()
        start_date = today - timedelta(days=days - 1)

        result: dict[str, int] = {}
        for i in range(days):
            current_date = start_date + timedelta(days=i)
            next_date = current_date + timedelta(days=1)
            count = await self.model.filter(
                created_at__gte=current_date.strftime("%Y-%m-%d"),
                created_at__lt=next_date.strftime("%Y-%m-%d"),
                is_deleted=False,
            ).count()
            result[current_date.strftime("%Y-%m-%d")] = count

        return result

    async def list_for_export(self, q: Q) -> list[AuditLog]:
        """Return model instances matching the filter for CSV export (newest first)."""
        return await self.model.filter(q).order_by("-created_at")

    async def count_between(self, start_time: datetime, end_time: datetime) -> int:
        """Count non-deleted logs created in [start_time, end_time)."""
        return await self.model.filter(created_at__gte=start_time, created_at__lt=end_time, is_deleted=False).count()

    async def list_recent(self, limit: int) -> list[AuditLog]:
        """Return the most recent non-deleted logs."""
        return await self.model.filter(is_deleted=False).order_by("-created_at").limit(limit)

    async def list_module_status_between(self, start_time: datetime, end_time: datetime) -> list[dict]:
        """Return (module, status) pairs in the window for chart aggregation."""
        return await self.model.filter(
            created_at__gte=start_time, created_at__lt=end_time, is_deleted=False
        ).values("module", "status")
