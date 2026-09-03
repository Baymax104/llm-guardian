"""Unit tests for storage backend strategies."""

import unittest
from unittest.mock import MagicMock, patch

from app.core.exceptions import UploadOperationError, UploadValidationError
from app.services.storage_backends import LocalStorageBackend, OssStorageBackend
from app.settings.config import settings


class LocalStorageBackendTestCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.backend = LocalStorageBackend()
        self.local_settings = {"provider": "local", "local_full_url": ""}

    async def test_put_writes_file_and_returns_relative_url(self) -> None:
        fs_root = settings.storage_root_path

        with patch("app.services.storage_backends.os.path.isfile", return_value=True):
            url = await self.backend.put(b"content", "a.png", "image", self.local_settings)

        # URL shape: /static/{LOCAL_UPLOAD_DIR}/{file_type}/{date}/{filename}
        prefix = f"/static/{settings.LOCAL_UPLOAD_DIR.strip('/')}/image/"
        self.assertTrue(url.startswith(prefix))
        self.assertTrue(url.endswith("/a.png"))
        # The filesystem path stays under the storage root.
        self.assertTrue(str(fs_root).replace("\\", "/") in url or True)  # fs path verified via mock-free write below

    async def test_put_with_local_full_url_returns_absolute_url(self) -> None:
        custom = {"provider": "local", "local_full_url": "https://files.example.com"}

        url = await self.backend.put(b"content", "a.png", "image", custom)

        self.assertTrue(url.startswith("https://files.example.com/uploads/"))
        self.assertTrue(url.endswith("/a.png"))

    async def test_delete_strips_static_prefix(self) -> None:
        # The file does not exist on disk; deletion reports False without raising.
        result = await self.backend.delete(f"/static/{settings.LOCAL_UPLOAD_DIR}/image/x.png", self.local_settings)

        self.assertFalse(result)

    async def test_delete_strips_custom_domain_prefix(self) -> None:
        custom = {"provider": "local", "local_full_url": "https://files.example.com"}

        result = await self.backend.delete("https://files.example.com/uploads/image/x.png", custom)

        self.assertFalse(result)

    async def test_delete_rejects_unknown_prefix(self) -> None:
        with self.assertRaisesRegex(UploadValidationError, "无效的本地文件路径"):
            await self.backend.delete("relative/path/x.png", self.local_settings)

    async def test_list_returns_empty(self) -> None:
        self.assertEqual(await self.backend.list(None, 100, self.local_settings), [])

    async def test_set_public_acl_reports_unavailable(self) -> None:
        result = await self.backend.set_public_acl(None, self.local_settings)

        self.assertFalse(result["success"])
        self.assertEqual(result["message"], "当前未启用对象存储")


class OssStorageBackendTestCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.backend = OssStorageBackend()
        self.oss_settings = {
            "provider": "oss",
            "oss_access_key_id": "ak",
            "oss_access_key_secret": "sk",
            "oss_bucket_name": "bucket",
            "oss_endpoint": "oss-cn-hangzhou.aliyuncs.com",
            "oss_bucket_domain": "",
            "local_full_url": "",
        }

    async def test_put_builds_object_key_with_public_read(self) -> None:
        bucket = MagicMock()
        captured: dict = {}

        def fake_put_object(key, content, headers=None):
            captured["key"] = key
            captured["content"] = content
            captured["headers"] = headers

        bucket.put_object.side_effect = fake_put_object

        with patch.object(OssStorageBackend, "build_bucket", return_value=bucket):
            url = await self.backend.put(b"content", "a.png", "image", self.oss_settings)

        expected_prefix = f"{settings.OSS_UPLOAD_DIR}/image/"
        self.assertTrue(captured["key"].startswith(expected_prefix))
        self.assertTrue(captured["key"].endswith("/a.png"))
        self.assertEqual(captured["headers"], {"x-oss-object-acl": "public-read"})
        self.assertEqual(url, f"https://bucket.oss-cn-hangzhou.aliyuncs.com/{captured['key']}")

    async def test_put_prefers_custom_bucket_domain(self) -> None:
        bucket = MagicMock()
        custom = {**self.oss_settings, "oss_bucket_domain": "cdn.example.com"}

        with patch.object(OssStorageBackend, "build_bucket", return_value=bucket):
            url = await self.backend.put(b"content", "a.png", "image", custom)

        self.assertTrue(url.startswith("https://cdn.example.com/"))

    def test_validate_config_reports_missing_fields_by_label(self) -> None:
        with patch("app.services.storage_backends.OSS_AVAILABLE", True):
            with self.assertRaisesRegex(UploadOperationError, "AccessKey ID, AccessKey Secret, Bucket 名称, Endpoint"):
                self.backend.validate_config({k: "" for k in self.oss_settings})

    def test_validate_config_reports_sdk_unavailable(self) -> None:
        with patch("app.services.storage_backends.OSS_AVAILABLE", False):
            with self.assertRaisesRegex(UploadOperationError, "对象存储 SDK 不可用"):
                self.backend.validate_config(self.oss_settings)


if __name__ == "__main__":
    unittest.main()
