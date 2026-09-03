"""审计日志 service 单元测试（数据访问经 patch.object mock，不连库）。"""

import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch

from app.core.container import Container
container = Container()
from app.core.exceptions import InvalidParameterError, RecordNotFoundError
from app.services.audit_log_service import AuditLogService

audit_log_service = container.audit_log_service()


class CursorCodecTestCase(unittest.TestCase):
    def test_cursor_round_trip(self) -> None:
        created_at = datetime(2026, 9, 3, 12, 0, 0)
        cursor = AuditLogService.encode_cursor(created_at, 42)

        decoded_at, decoded_id = AuditLogService.decode_cursor(cursor)
        self.assertEqual(decoded_at, created_at)
        self.assertEqual(decoded_id, 42)

    def test_decode_rejects_garbage_cursor(self) -> None:
        for bad in ("not-a-cursor", "####", "e30="):
            with self.assertRaises(InvalidParameterError):
                AuditLogService.decode_cursor(bad)


class ListLogsTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_list_logs_builds_result_and_next_cursor(self) -> None:
        rows = [
            {"id": 2, "created_at": datetime(2026, 9, 2, 10, 0, 0)},
            {"id": 1, "created_at": datetime(2026, 9, 1, 10, 0, 0)},
            {"id": 0, "created_at": datetime(2026, 8, 31, 10, 0, 0)},
        ]
        repo = audit_log_service.audit_log_repository

        with (
            patch.object(repo, "build_filter", return_value=None) as build_filter,
            patch.object(repo, "list_page", new=AsyncMock(return_value=(3, rows))) as list_page,
        ):
            result = await audit_log_service.list_logs(page_size=2, username="admin")

        build_filter.assert_called_once()
        list_page.assert_awaited_once()
        self.assertEqual(result["total"], 3)
        self.assertEqual(len(result["data"]), 2)
        self.assertTrue(result["has_more"])
        self.assertEqual(result["next_cursor"], AuditLogService.encode_cursor(rows[1]["created_at"], rows[1]["id"]))

    async def test_list_logs_without_more_has_no_cursor(self) -> None:
        rows = [{"id": 1, "created_at": datetime(2026, 9, 1, 10, 0, 0)}]
        with patch.object(
            audit_log_service.audit_log_repository,
            "list_page",
            new=AsyncMock(return_value=(1, rows)),
        ):
            result = await audit_log_service.list_logs(page_size=10)

        self.assertFalse(result["has_more"])
        self.assertIsNone(result["next_cursor"])


class DetailAndDeleteTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_detail_missing_raises_not_found(self) -> None:
        with patch.object(
            audit_log_service.audit_log_repository,
            "get_detail",
            new=AsyncMock(return_value=None),
        ):
            with self.assertRaises(RecordNotFoundError):
                await audit_log_service.get_log_detail(999)

    async def test_delete_log_checks_existence(self) -> None:
        repo = audit_log_service.audit_log_repository
        with (
            patch.object(repo, "exists", new=AsyncMock(return_value=False)),
            patch.object(repo, "soft_delete", new=AsyncMock()) as soft_delete,
        ):
            with self.assertRaises(RecordNotFoundError):
                await audit_log_service.delete_log(1)
        soft_delete.assert_not_awaited()

    async def test_batch_delete_rejects_empty_ids(self) -> None:
        with patch.object(
            audit_log_service.audit_log_repository,
            "batch_soft_delete",
            new=AsyncMock(return_value=0),
        ) as batch:
            with self.assertRaises(InvalidParameterError):
                await audit_log_service.batch_delete_logs([])
        batch.assert_not_awaited()

    async def test_clear_logs_delegates_days(self) -> None:
        with patch.object(
            audit_log_service.audit_log_repository,
            "clear",
            new=AsyncMock(return_value=5),
        ) as clear:
            count = await audit_log_service.clear_logs(days=7)
        clear.assert_awaited_once_with(7)
        self.assertEqual(count, 5)


class ExportTestCase(unittest.IsolatedAsyncioTestCase):
    def test_prepare_export_filename_format(self) -> None:
        filename = audit_log_service.prepare_export()
        self.assertTrue(filename.startswith("auditlog_export_"))
        self.assertTrue(filename.endswith(".csv"))

    async def test_write_export_csv_writes_header_and_rows(self) -> None:
        import tempfile

        log_row = type(
            "FakeLog",
            (),
            {
                "id": 1,
                "user_id": 1,
                "username": "admin",
                "module": "基础模块",
                "summary": "登录",
                "method": "POST",
                "path": "/api/v1/base/access_token",
                "status": 200,
                "response_time": 12,
                "ip_address": "127.0.0.1",
                "operation_type": "登录",
                "log_level": "info",
                "created_at": datetime(2026, 9, 3, 10, 0, 0),
                "updated_at": datetime(2026, 9, 3, 10, 0, 0),
            },
        )

        with patch.object(
            audit_log_service.audit_log_repository,
            "list_for_export",
            new=AsyncMock(return_value=[log_row]),
        ):
            with tempfile.TemporaryDirectory() as tmpdir:
                export_path = str(Path(tmpdir) / "out" / "export.csv")
                await audit_log_service.write_export_csv(None, None, {}, export_path)

                content = Path(export_path).read_text(encoding="utf-8-sig")
                self.assertIn("用户名", content)
                self.assertIn("admin", content)

    def test_resolve_download_path_rejects_traversal(self) -> None:
        for bad in ("../secrets.csv", "a/b.csv", "a\\b.csv"):
            with self.assertRaises(InvalidParameterError):
                audit_log_service.resolve_download_path(bad)

    def test_resolve_download_path_missing_file(self) -> None:
        with self.assertRaises(RecordNotFoundError):
            audit_log_service.resolve_download_path("auditlog_export_not_exists.csv")


if __name__ == "__main__":
    unittest.main()
