from __future__ import annotations

from datetime import datetime
from typing import Any

from tortoise.expressions import Q

from app.models import CallLog
from app.repositories.base import BaseRepository

CALL_LOG_LIST_FIELDS = (
    "id",
    "proxy_id",
    "proxy_name",
    "api_key_id",
    "stream",
    "outcome",
    "blocked_rule_id",
    "blocked_rule_name",
    "duration_ms",
    "error_message",
    "created_at",
)


class CallLogRepository(BaseRepository):
    """调用明细数据访问（埋点写入、游标分页、窗口取数）。聚合在应用侧完成，避免 SQLite 方言 SQL。"""

    def __init__(self) -> None:
        super().__init__(model=CallLog)

    async def add_log(self, data: dict[str, Any]) -> None:
        """网关埋点写入（fire-and-forget 调用，字段由调用方保证）。"""
        await CallLog.create(**data)

    async def list_page(self, user_id: int, cursor_q: Q | None, page_size: int) -> tuple[int, list[dict]]:
        """Return (total, rows) for cursor-based pagination (rows fetch page_size+1 for has_more)."""
        base_q = Q(user_id=user_id)
        query_q = base_q & cursor_q if cursor_q is not None else base_q
        total = await CallLog.filter(base_q).count()
        rows = (
            await CallLog.filter(query_q).order_by("-created_at", "-id").limit(page_size + 1).values(*CALL_LOG_LIST_FIELDS)
        )
        return total, rows

    async def stats_kpi(self, user_id: int, start: datetime) -> dict:
        """KPI 口径：total 全量、blocked 拦截数、avg_duration_ms 全部结果平均（含上游错误）。"""
        rows = await CallLog.filter(user_id=user_id, created_at__gte=start).values_list("outcome", "duration_ms")
        total = len(rows)
        blocked = sum(1 for outcome, _ in rows if outcome == "blocked")
        durations = [duration for _, duration in rows]
        avg_duration_ms = round(sum(durations) / len(durations)) if durations else 0
        return {"total": total, "blocked": blocked, "avg_duration_ms": avg_duration_ms}

    async def list_between(self, user_id: int, start: datetime) -> list[dict]:
        """窗口内明细行（趋势分桶与 Top 分布的应用侧聚合输入）。"""
        return await CallLog.filter(user_id=user_id, created_at__gte=start).values(
            "outcome",
            "proxy_id",
            "proxy_name",
            "blocked_rule_id",
            "blocked_rule_name",
            "created_at",
        )
