from __future__ import annotations

import asyncio
from collections import Counter
from datetime import datetime, time, timedelta

from app.repositories.api_repository import ApiRepository
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.schemas.runtime_config import RuntimeConfig
from app.settings import settings

STATUS_DISTRIBUTION_LABELS = {
    "2xx": "2xx 成功",
    "3xx": "3xx 重定向",
    "4xx": "4xx 请求异常",
    "5xx": "5xx 服务异常",
    "other": "其他状态",
}


def _calculate_share(count: int, total: int) -> int:
    if total <= 0:
        return 0
    return round((count / total) * 100)


def _resolve_status_bucket(status: int | None) -> str:
    try:
        status_code = int(status)
    except (TypeError, ValueError):
        return "other"

    if 200 <= status_code < 300:
        return "2xx"
    if 300 <= status_code < 400:
        return "3xx"
    if 400 <= status_code < 500:
        return "4xx"
    if 500 <= status_code < 600:
        return "5xx"
    return "other"


def _build_module_activity(rows: list[dict], limit: int = 5) -> list[dict]:
    total = len(rows)
    module_counter = Counter((row.get("module") or "基础模块") for row in rows)

    return [
        {
            "key": label,
            "label": label,
            "count": count,
            "share": _calculate_share(count, total),
        }
        for label, count in module_counter.most_common(limit)
    ]


def _build_status_distribution(rows: list[dict]) -> list[dict]:
    total = len(rows)
    status_counter = Counter(_resolve_status_bucket(row.get("status")) for row in rows)
    distribution: list[dict] = []

    for key in ("2xx", "3xx", "4xx", "5xx", "other"):
        count = status_counter.get(key, 0)
        if count <= 0:
            continue

        distribution.append(
            {
                "key": key,
                "label": STATUS_DISTRIBUTION_LABELS[key],
                "count": count,
                "share": _calculate_share(count, total),
            }
        )

    return distribution


class OverviewService:
    """平台概览编排（今日/近 7 日统计、图表聚合、系统元数据）。"""

    def __init__(
        self,
        user_repository: UserRepository,
        role_repository: RoleRepository,
        api_repository: ApiRepository,
        audit_log_repository: AuditLogRepository,
        runtime_config: RuntimeConfig,
    ) -> None:
        self.user_repository = user_repository
        self.role_repository = role_repository
        self.api_repository = api_repository
        self.audit_log_repository = audit_log_repository
        self.runtime_config = runtime_config

    async def get_platform_overview(self) -> dict:
        today_start = datetime.combine(datetime.now().date(), time.min)
        today_end = today_start + timedelta(days=1)
        trend_start = today_start - timedelta(days=6)

        (
            user_total,
            active_user_total,
            role_total,
            api_total,
            today_audit_total,
            recent_logs,
            audit_statistics,
            chart_rows,
        ) = await asyncio.gather(
            self.user_repository.count_all(),
            self.user_repository.count_active(),
            self.role_repository.count_all(),
            self.api_repository.count_all(),
            self.audit_log_repository.count_between(today_start, today_end),
            self.audit_log_repository.list_recent(8),
            self.audit_log_repository.get_statistics(days=7),
            self.audit_log_repository.list_module_status_between(trend_start, today_end),
        )

        recent_activities = []
        for log in recent_logs:
            created_at_value = log.created_at.strftime(settings.DATETIME_FORMAT) if log.created_at else None
            recent_activities.append(
                {
                    "id": log.id,
                    "username": log.username or "system",
                    "module": log.module or "基础模块",
                    "action": log.summary or log.operation_type or f"{log.method} {log.path}",
                    "path": log.path,
                    "method": log.method,
                    "status": log.status,
                    "log_level": log.log_level,
                    "response_time": log.response_time,
                    "created_at": created_at_value,
                }
            )

        audit_trend = [{"date": date, "count": count} for date, count in audit_statistics.items()]
        module_activity = _build_module_activity(chart_rows)
        status_distribution = _build_status_distribution(chart_rows)

        return {
            "summary": {
                "user_total": user_total,
                "active_user_total": active_user_total,
                "role_total": role_total,
                "api_total": api_total,
                "today_audit_total": today_audit_total,
            },
            "system": {
                "app_title": self.runtime_config.application.app_title,
                "version": settings.VERSION,
                "environment": settings.APP_ENV,
                "database": settings.DB_CONNECTION,
                "access_log_enabled": settings.LOG_ENABLE_ACCESS_LOG,
                "startup_side_effects_enabled": False,
                "migration_mode": "explicit",
                "seed_mode": "explicit",
                "api_catalog_mode": "explicit",
                "management_entry": "python -m app",
            },
            "audit_trend": audit_trend,
            "charts": {
                "module_activity": module_activity,
                "status_distribution": status_distribution,
            },
            "recent_activities": recent_activities,
        }
