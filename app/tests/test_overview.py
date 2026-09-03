import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.core.container import Container
container = Container()
from app.services.overview_service import (
    OverviewService,
    _build_module_activity,
    _build_status_distribution,
)

overview_service = container.overview_service()


class OverviewAggregationTestCase(unittest.TestCase):
    def test_build_module_activity_returns_ranked_top_modules(self) -> None:
        rows = [
            {"module": "用户管理"},
            {"module": "用户管理"},
            {"module": ""},
            {"module": "审计日志"},
            {"module": "用户管理"},
        ]

        result = _build_module_activity(rows, limit=2)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["label"], "用户管理")
        self.assertEqual(result[0]["count"], 3)
        self.assertEqual(result[0]["share"], 60)
        self.assertEqual(result[1]["label"], "基础模块")
        self.assertEqual(result[1]["count"], 1)

    def test_build_status_distribution_groups_status_by_family(self) -> None:
        rows = [
            {"status": 200},
            {"status": 201},
            {"status": 302},
            {"status": 404},
            {"status": 500},
            {"status": None},
        ]

        result = _build_status_distribution(rows)

        self.assertEqual([item["key"] for item in result], ["2xx", "3xx", "4xx", "5xx", "other"])
        self.assertEqual(result[0]["count"], 2)
        self.assertEqual(result[0]["share"], 33)
        self.assertEqual(result[3]["count"], 1)
        self.assertEqual(result[4]["label"], "其他状态")


class OverviewContractTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_platform_overview_exposes_explicit_operations_model(self) -> None:
        recent_logs = [
            SimpleNamespace(
                id=9,
                username="auditor",
                module="审计日志",
                summary="查看审计记录",
                operation_type="查看",
                method="GET",
                path="/api/v1/auditlog/list",
                status=200,
                log_level="info",
                response_time=12,
                created_at=datetime(2026, 3, 18, 10, 30, 0),
            )
        ]

        with (
            patch.object(overview_service.user_repository, "count_all", new=AsyncMock(return_value=5)),
            patch.object(overview_service.user_repository, "count_active", new=AsyncMock(return_value=4)),
            patch.object(overview_service.role_repository, "count_all", new=AsyncMock(return_value=2)),
            patch.object(overview_service.api_repository, "count_all", new=AsyncMock(return_value=18)),
            patch.object(overview_service.audit_log_repository, "count_between", new=AsyncMock(return_value=7)),
            patch.object(overview_service.audit_log_repository, "list_recent", new=AsyncMock(return_value=recent_logs)),
            patch.object(
                overview_service.audit_log_repository,
                "get_statistics",
                new=AsyncMock(return_value={"2026-03-18": 1}),
            ),
            patch.object(
                overview_service.audit_log_repository,
                "list_module_status_between",
                new=AsyncMock(return_value=[{"module": "审计日志", "status": 200}]),
            ),
        ):
            result = await overview_service.get_platform_overview()

        summary = result["summary"]
        self.assertEqual(summary["user_total"], 5)
        self.assertEqual(summary["active_user_total"], 4)
        self.assertEqual(summary["role_total"], 2)
        self.assertEqual(summary["api_total"], 18)
        self.assertEqual(summary["today_audit_total"], 7)

        system = result["system"]
        self.assertIn("app_title", system)
        self.assertIn("migration_mode", system)
        self.assertIn("seed_mode", system)
        self.assertIn("api_catalog_mode", system)
        self.assertFalse(system["startup_side_effects_enabled"])
        self.assertEqual(system["management_entry"], "python -m app")
        self.assertNotIn("title", system)
        self.assertNotIn("run_migrations_on_startup", system)
        self.assertNotIn("seed_base_data_on_startup", system)
        self.assertNotIn("refresh_api_metadata_on_startup", system)

        self.assertEqual(result["audit_trend"], [{"date": "2026-03-18", "count": 1}])
        self.assertEqual(len(result["charts"]["module_activity"]), 1)
        self.assertEqual(len(result["charts"]["status_distribution"]), 1)

        self.assertEqual(len(result["recent_activities"]), 1)
        activity = result["recent_activities"][0]
        self.assertEqual(activity["username"], "auditor")
        self.assertIn("created_at", activity)
        self.assertNotIn("time", activity)

    async def test_recent_activity_falls_back_to_operation_and_path(self) -> None:
        fallback_log = SimpleNamespace(
            id=10,
            username="",
            module="",
            summary="",
            operation_type="",
            method="POST",
            path="/api/v1/base/login",
            status=200,
            log_level="info",
            response_time=5,
            created_at=None,
        )

        with (
            patch.object(overview_service.user_repository, "count_all", new=AsyncMock(return_value=1)),
            patch.object(overview_service.user_repository, "count_active", new=AsyncMock(return_value=1)),
            patch.object(overview_service.role_repository, "count_all", new=AsyncMock(return_value=1)),
            patch.object(overview_service.api_repository, "count_all", new=AsyncMock(return_value=1)),
            patch.object(overview_service.audit_log_repository, "count_between", new=AsyncMock(return_value=0)),
            patch.object(
                overview_service.audit_log_repository, "list_recent", new=AsyncMock(return_value=[fallback_log])
            ),
            patch.object(overview_service.audit_log_repository, "get_statistics", new=AsyncMock(return_value={})),
            patch.object(overview_service.audit_log_repository, "list_module_status_between", new=AsyncMock(return_value=[])),
        ):
            result = await overview_service.get_platform_overview()

        activity = result["recent_activities"][0]
        self.assertEqual(activity["username"], "system")
        self.assertEqual(activity["module"], "基础模块")
        self.assertEqual(activity["action"], "POST /api/v1/base/login")
        self.assertIsNone(activity["created_at"])


if __name__ == "__main__":
    unittest.main()
