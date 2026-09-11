import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.core.exceptions import InvalidParameterError
from app.repositories.call_log_repository import CallLogRepository
from app.services.dashboard_service import DashboardService, build_trend

service = DashboardService(CallLogRepository())


def make_row(**overrides):
    base = {
        "outcome": "success",
        "proxy_id": 1,
        "proxy_name": "测试代理",
        "blocked_rule_id": None,
        "blocked_rule_name": None,
        "created_at": datetime.now(),
    }
    base.update(overrides)
    return base


class DashboardStatsTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_stats_aggregates(self) -> None:
        now = datetime.now()
        kpi = {"total": 10, "blocked": 3, "avg_duration_ms": 123}
        rows = [
            make_row(proxy_id=1, proxy_name="A", outcome="success"),
            make_row(proxy_id=1, proxy_name="A", outcome="blocked", blocked_rule_id=5, blocked_rule_name="词表"),
            make_row(proxy_id=2, proxy_name="B", outcome="success"),
            make_row(proxy_id=2, proxy_name="B", outcome="blocked", blocked_rule_id=5, blocked_rule_name="词表"),
            make_row(proxy_id=2, proxy_name="B", outcome="blocked", blocked_rule_id=7, blocked_rule_name="长度"),
        ]
        with (
            patch.object(service.call_log_repository, "stats_kpi", new=AsyncMock(return_value=kpi)),
            patch.object(service.call_log_repository, "list_between", new=AsyncMock(return_value=rows)),
        ):
            result = await service.get_stats(1, "7d")

        self.assertEqual(result["range"], "7d")
        self.assertEqual(result["kpi"]["total"], 10)
        self.assertEqual(result["kpi"]["blocked"], 3)
        self.assertEqual(result["kpi"]["blocked_rate"], 30.0)
        # 趋势：7 个自然日桶，时间正序（窗口过滤由 repository list_between 保证）
        trend = result["trend"]
        self.assertEqual(len(trend), 7)
        self.assertEqual(sum(item["total"] for item in trend), 5)
        self.assertEqual(sum(item["blocked"] for item in trend), 3)
        # 按代理聚合：total 降序（B=3 在前，A=2）
        self.assertEqual([item["proxy_name"] for item in result["proxy_top"]], ["B", "A"])
        self.assertEqual(result["proxy_top"][0]["blocked"], 2)
        # 按规则聚合：词表=2、长度=1，count 降序
        self.assertEqual(result["rule_top"][0]["rule_name"], "词表")
        self.assertEqual(result["rule_top"][0]["count"], 2)
        self.assertEqual(result["rule_top"][1]["count"], 1)

    async def test_get_stats_empty(self) -> None:
        kpi = {"total": 0, "blocked": 0, "avg_duration_ms": 0}
        with (
            patch.object(service.call_log_repository, "stats_kpi", new=AsyncMock(return_value=kpi)),
            patch.object(service.call_log_repository, "list_between", new=AsyncMock(return_value=[])),
        ):
            result = await service.get_stats(1, "24h")

        self.assertEqual(result["kpi"]["blocked_rate"], 0.0)
        self.assertEqual(len(result["trend"]), 24)
        self.assertTrue(all(item["total"] == 0 for item in result["trend"]))
        self.assertEqual(result["proxy_top"], [])
        self.assertEqual(result["rule_top"], [])

    async def test_get_stats_normalizes_aware_created_at(self) -> None:
        # Tortoise 配置 timezone 后读出的行带 tzinfo（aware），桶键为 naive——归一化后仍需正确落桶
        aware_now = datetime.now().astimezone()
        kpi = {"total": 2, "blocked": 1, "avg_duration_ms": 10}
        rows = [
            make_row(outcome="success", created_at=aware_now),
            make_row(outcome="blocked", blocked_rule_id=5, blocked_rule_name="词表", created_at=aware_now),
        ]
        with (
            patch.object(service.call_log_repository, "stats_kpi", new=AsyncMock(return_value=kpi)),
            patch.object(service.call_log_repository, "list_between", new=AsyncMock(return_value=rows)),
        ):
            result = await service.get_stats(1, "7d")

        trend = result["trend"]
        self.assertEqual(sum(item["total"] for item in trend), 2)
        self.assertEqual(sum(item["blocked"] for item in trend), 1)

    async def test_get_stats_invalid_range(self) -> None:
        with self.assertRaises(InvalidParameterError):
            await service.get_stats(1, "90d")

    def test_build_trend_24h_buckets(self) -> None:
        rows = [
            make_row(created_at=datetime.now()),
            make_row(outcome="blocked", created_at=datetime.now() - timedelta(hours=1)),
            make_row(created_at=datetime.now() - timedelta(hours=2)),
        ]
        trend = build_trend(rows, "24h")
        self.assertEqual(len(trend), 24)
        self.assertEqual(sum(item["total"] for item in trend), 3)
        self.assertEqual(sum(item["blocked"] for item in trend), 1)
        # 时间正序：最后一桶是当前小时
        self.assertEqual(trend[-1]["total"], 1)
        self.assertEqual(trend[-2]["total"], 1)
        self.assertEqual(trend[-2]["blocked"], 1)


class DashboardLogsTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_list_logs_first_page(self) -> None:
        rows = [make_row(id=i, duration_ms=10, stream=False, api_key_id=1, error_message=None) for i in range(5, 0, -1)]
        total = len(rows)
        with patch.object(
            service.call_log_repository,
            "list_page",
            new=AsyncMock(return_value=(total, rows + [make_row(id=0, duration_ms=1, stream=False)])),
        ):
            result = await service.list_logs(user_id=1, page_size=5)

        self.assertEqual(result["total"], 5)
        self.assertTrue(result["has_more"])
        self.assertEqual(len(result["data"]), 5)
        self.assertTrue(result["next_cursor"])

    async def test_list_logs_next_page(self) -> None:
        cursor = DashboardService.encode_cursor(datetime.now().isoformat(), 3)
        rows = [make_row(id=2, duration_ms=8, stream=False, api_key_id=1, error_message=None)]
        with patch.object(
            service.call_log_repository, "list_page", new=AsyncMock(return_value=(5, rows))
        ) as mock_list_page:
            result = await service.list_logs(user_id=1, page_size=5, cursor=cursor)

        self.assertFalse(result["has_more"])
        self.assertIsNone(result["next_cursor"])
        # cursor 条件已传入
        self.assertIsNotNone(mock_list_page.call_args[0][1])

    async def test_list_logs_invalid_cursor(self) -> None:
        with self.assertRaises(InvalidParameterError):
            await service.list_logs(user_id=1, page_size=5, cursor="not-a-cursor")


if __name__ == "__main__":
    unittest.main()
