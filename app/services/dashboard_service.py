"""仪表盘业务编排：调用统计聚合（应用侧分桶）与调用明细游标分页。"""

from __future__ import annotations

import base64
import json
from datetime import datetime, timedelta

from tortoise.expressions import Q

from app.core.exceptions import InvalidParameterError
from app.repositories.call_log_repository import CallLogRepository

# 时间范围（小时）与分桶粒度：24h 按小时分桶，7d/30d 按自然日分桶
RANGE_HOURS: dict[str, int] = {"24h": 24, "7d": 24 * 7, "30d": 24 * 30}
TOP_N = 10


def resolve_range_start(range_key: str) -> datetime:
    """Return the window start for a range key (naive local time, same as storage)."""
    hours = RANGE_HOURS.get(range_key)
    if hours is None:
        raise InvalidParameterError("无效的时间范围")
    return datetime.now() - timedelta(hours=hours)


def bucket_key(created_at: datetime, range_key: str) -> datetime:
    """桶对齐键：24h 截到小时，7d/30d 截到自然日。"""
    if range_key == "24h":
        return created_at.replace(minute=0, second=0, microsecond=0)
    return created_at.replace(hour=0, minute=0, second=0, microsecond=0)


def _as_naive_local(value: datetime) -> datetime:
    """归一化 naive 本地时间：Tortoise 配置 timezone 后读出的行带 tzinfo（aware），
    与 ``datetime.now()`` 生成的桶键（naive）类型不一致会导致 dict 查找永不命中、趋势全 0。"""
    if value.tzinfo is not None:
        return value.astimezone().replace(tzinfo=None)
    return value


def build_trend(rows: list[dict], range_key: str) -> list[dict]:
    """趋势分桶（时间正序、空桶补零）。24h 为当前小时往前 24 个小时桶；7d/30d 为自然日桶。"""
    now = datetime.now()
    if range_key == "24h":
        first = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=23)
        keys = [first + timedelta(hours=i) for i in range(24)]
        label_format = "%m-%d %H:00"
    else:
        days = RANGE_HOURS[range_key] // 24
        first = (now - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
        keys = [first + timedelta(days=i) for i in range(days)]
        label_format = "%m-%d"

    buckets: dict[datetime, dict] = {key: {"total": 0, "blocked": 0} for key in keys}
    for row in rows:
        key = bucket_key(_as_naive_local(row["created_at"]), range_key)
        if key in buckets:
            buckets[key]["total"] += 1
            if row["outcome"] == "blocked":
                buckets[key]["blocked"] += 1

    return [
        {"label": key.strftime(label_format), "total": buckets[key]["total"], "blocked": buckets[key]["blocked"]}
        for key in keys
    ]


def build_proxy_top(rows: list[dict]) -> list[dict]:
    """按代理聚合请求数与拦截数，请求数降序 Top N。"""
    stats: dict[int, dict] = {}
    for row in rows:
        item = stats.setdefault(
            row["proxy_id"], {"proxy_id": row["proxy_id"], "proxy_name": row["proxy_name"], "total": 0, "blocked": 0}
        )
        item["total"] += 1
        if row["outcome"] == "blocked":
            item["blocked"] += 1
    return sorted(stats.values(), key=lambda item: item["total"], reverse=True)[:TOP_N]


def build_rule_top(rows: list[dict]) -> list[dict]:
    """拦截归因：按首条违规规则聚合命中次数，降序 Top N。"""
    stats: dict[int, dict] = {}
    for row in rows:
        if row["outcome"] != "blocked" or row["blocked_rule_id"] is None:
            continue
        item = stats.setdefault(
            row["blocked_rule_id"],
            {"rule_id": row["blocked_rule_id"], "rule_name": row["blocked_rule_name"], "count": 0},
        )
        item["count"] += 1
    return sorted(stats.values(), key=lambda item: item["count"], reverse=True)[:TOP_N]


class DashboardService:
    """仪表盘业务编排：统计聚合与明细分页。"""

    def __init__(self, call_log_repository: CallLogRepository) -> None:
        self.call_log_repository = call_log_repository

    # ------------------------------------------------------------------
    # 游标协议（base64 + json，与审计日志分页同款）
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

    async def get_stats(self, user_id: int, range_key: str = "7d") -> dict:
        """统计聚合：KPI + 趋势分桶 + 按代理/按规则 Top N（均限当前用户窗口内数据）。"""
        if range_key not in RANGE_HOURS:
            raise InvalidParameterError("无效的时间范围")

        start = resolve_range_start(range_key)
        kpi = await self.call_log_repository.stats_kpi(user_id, start)
        rows = await self.call_log_repository.list_between(user_id, start)

        blocked_rate = round(kpi["blocked"] / kpi["total"] * 100, 1) if kpi["total"] else 0.0
        return {
            "range": range_key,
            "kpi": {**kpi, "blocked_rate": blocked_rate},
            "trend": build_trend(rows, range_key),
            "proxy_top": build_proxy_top(rows),
            "rule_top": build_rule_top(rows),
        }

    async def list_logs(self, *, user_id: int, page_size: int, cursor: str | None = None) -> dict:
        """调用明细分页：created_at+id 复合游标，倒序翻页。"""
        cursor_q: Q | None = None
        if cursor:
            cursor_created_at, cursor_id = self.decode_cursor(cursor)
            cursor_q = Q(created_at__lt=cursor_created_at) | (Q(created_at=cursor_created_at) & Q(id__lt=cursor_id))

        total, rows = await self.call_log_repository.list_page(user_id, cursor_q, page_size)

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
