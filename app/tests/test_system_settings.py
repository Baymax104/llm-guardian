import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi import APIRouter, Depends
from fastapi import HTTPException
from pydantic import ValidationError as PydanticValidationError

import app.application as app_module
from app.core.container import Container
container = Container()
from app.repositories.api_repository import ApiRepository
from app.schemas.runtime_config import (
    ApplicationRuntimeSettings,
    LoggingRuntimeSettings,
    SecurityRuntimeSettings,
)
from app.schemas.system_settings import (
    ApplicationSettingsUpdate,
    LoggingSettingsUpdate,
    SecuritySettingsUpdate,
    StorageProvider,
    StorageSettingsUpdate,
)
from app.settings import settings

system_setting_service = container.system_setting_service()
upload_service = container.upload_service()


class SystemSettingServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_application_settings_defaults_to_runtime_settings(self) -> None:
        with patch.object(system_setting_service.system_setting_repository, "get_value", new=AsyncMock(return_value=None),
        ):
            data = await system_setting_service.get_application_settings()

        expected = ApplicationRuntimeSettings().model_dump()
        for key, value in expected.items():
            self.assertEqual(data[key], value)
        self.assertNotIn("debug", data)
        self.assertNotIn("environment", data)
        self.assertEqual(data["timezone"], "Asia/Shanghai")

    async def test_get_logging_settings_defaults_to_runtime_settings(self) -> None:
        with patch.object(system_setting_service.system_setting_repository, "get_value", new=AsyncMock(return_value=None),
        ):
            data = await system_setting_service.get_logging_settings()

        expected = LoggingRuntimeSettings().model_dump()
        for key, value in expected.items():
            self.assertEqual(data[key], value)
        self.assertNotIn("logs_root", data)
        self.assertNotIn("log_enable_access_log", data)
        self.assertNotIn("access_log_requires_restart", data)

    async def test_get_storage_settings_defaults_to_local_mode(self) -> None:
        with patch.object(system_setting_service.system_setting_repository, "get_value", new=AsyncMock(return_value=None),
        ):
            data = await system_setting_service.get_storage_settings()

        self.assertEqual(data["provider"], StorageProvider.LOCAL.value)
        self.assertEqual(data["local_full_url"], "")
        # 上传目录为静态配置，不在热更响应契约中。
        self.assertNotIn("local_upload_dir", data)
        self.assertNotIn("oss_upload_dir", data)
        self.assertNotIn("local_url_prefix", data)

    async def test_update_storage_settings_persists_normalized_payload(self) -> None:
        saved_payload: dict = {}

        async def fake_set_value(*, key: str, value: dict, description: str | None = None):
            saved_payload.clear()
            saved_payload.update(value)
            return None

        async def fake_get_value(key: str, default=None):
            return saved_payload or default

        payload = StorageSettingsUpdate(
            provider=StorageProvider.OSS,
            local_full_url="https://files.example.com",
            oss_access_key_id="access-key",
            oss_access_key_secret="secret-key",
            oss_bucket_name="media-bucket",
            oss_endpoint="oss-cn-hangzhou.aliyuncs.com",
            oss_bucket_domain="cdn.example.com",
        )

        with (
            patch.object(system_setting_service.system_setting_repository, "set_value", new=AsyncMock(side_effect=fake_set_value),
            ),
            patch.object(system_setting_service.system_setting_repository, "get_value", new=AsyncMock(side_effect=fake_get_value),
            ),
        ):
            data = await system_setting_service.update_storage_settings(payload)

        self.assertEqual(saved_payload["provider"], StorageProvider.OSS.value)
        self.assertEqual(saved_payload["local_full_url"], "https://files.example.com")
        self.assertEqual(data["oss_bucket_domain"], "cdn.example.com")
        # 目录字段已从热更契约移除：payload 与响应均不含目录键。
        self.assertNotIn("local_upload_dir", saved_payload)
        self.assertNotIn("oss_upload_dir", saved_payload)

    async def test_update_application_settings_persists_and_applies_runtime_payload(self) -> None:
        saved_payload: dict = {}

        async def fake_set_value(*, key: str, value: dict, description: str | None = None):
            saved_payload.clear()
            saved_payload.update(value)
            return None

        async def fake_get_value(key: str, default=None):
            return saved_payload or default

        payload = ApplicationSettingsUpdate(
            app_title="Control Hub",
            project_name="Control Platform",
            app_description="Unified admin control center",
            login_page_image_url="/static/uploads/image/20260326/login.webp",
            login_page_image_mode="cover",
            login_page_image_zoom=1.45,
            login_page_image_position_x=38.5,
            login_page_image_position_y=62.0,
            notification_position="bottom-left",
            notification_duration=6500,
            notification_visible_toasts=5,
        )

        try:
            with (
                patch.object(system_setting_service.system_setting_repository, "set_value", new=AsyncMock(side_effect=fake_set_value),
                ),
                patch.object(system_setting_service.system_setting_repository, "get_value", new=AsyncMock(side_effect=fake_get_value),
                ),
            ):
                data = await system_setting_service.update_application_settings(payload)

            self.assertEqual(saved_payload["app_title"], "Control Hub")
            self.assertEqual(saved_payload["project_name"], "Control Platform")
            self.assertEqual(saved_payload["app_description"], "Unified admin control center")
            self.assertNotIn("debug", saved_payload)
            self.assertEqual(saved_payload["login_page_image_url"], "/static/uploads/image/20260326/login.webp")
            self.assertEqual(saved_payload["notification_position"], "bottom-left")
            # RuntimeConfig 引用被替换为新值（内存即时生效）
            self.assertEqual(system_setting_service.runtime_config.application.app_title, "Control Hub")
            self.assertEqual(system_setting_service.runtime_config.application.notification_duration, 6500)
            self.assertEqual(data["app_title"], "Control Hub")
            self.assertEqual(data["login_page_image_url"], "/static/uploads/image/20260326/login.webp")
            self.assertNotIn("debug", data)
        finally:
            system_setting_service.runtime_config.application = ApplicationRuntimeSettings()

    async def test_update_application_settings_normalizes_proxy_base_url(self) -> None:
        saved_payload: dict = {}

        async def fake_set_value(*, key: str, value: dict, description: str | None = None):
            saved_payload.clear()
            saved_payload.update(value)
            return None

        async def fake_get_value(key: str, default=None):
            return saved_payload or default

        payload = ApplicationSettingsUpdate(app_title="Hub", proxy_base_url="https://api.example.com/")

        try:
            with (
                patch.object(system_setting_service.system_setting_repository, "set_value", new=AsyncMock(side_effect=fake_set_value),
                ),
                patch.object(system_setting_service.system_setting_repository, "get_value", new=AsyncMock(side_effect=fake_get_value),
                ),
            ):
                data = await system_setting_service.update_application_settings(payload)

            self.assertEqual(saved_payload["proxy_base_url"], "https://api.example.com")
            self.assertEqual(system_setting_service.runtime_config.application.proxy_base_url, "https://api.example.com")
            self.assertEqual(data["proxy_base_url"], "https://api.example.com")
        finally:
            system_setting_service.runtime_config.application = ApplicationRuntimeSettings()

    def test_application_settings_reject_invalid_proxy_base_url(self) -> None:
        with self.assertRaises(PydanticValidationError):
            ApplicationSettingsUpdate(app_title="Hub", proxy_base_url="ftp://example.com")
        with self.assertRaises(PydanticValidationError):
            ApplicationSettingsUpdate(app_title="Hub", proxy_base_url="api.example.com")

    def test_application_settings_allows_empty_proxy_base_url(self) -> None:
        payload = ApplicationSettingsUpdate(app_title="Hub", proxy_base_url="  ")
        self.assertEqual(payload.proxy_base_url, "")

    def test_application_settings_normalizes_timezone(self) -> None:
        payload = ApplicationSettingsUpdate(app_title="Hub", timezone="  America/New_York  ")
        self.assertEqual(payload.timezone, "America/New_York")

    def test_application_settings_reject_empty_timezone(self) -> None:
        with self.assertRaises(PydanticValidationError):
            ApplicationSettingsUpdate(app_title="Hub", timezone="   ")

    async def test_update_logging_settings_persists_and_applies_runtime_payload(self) -> None:
        saved_payload: dict = {}

        async def fake_set_value(*, key: str, value: dict, description: str | None = None):
            saved_payload.clear()
            saved_payload.update(value)
            return None

        async def fake_get_value(key: str, default=None):
            return saved_payload or default

        payload = LoggingSettingsUpdate(
            log_retention_days=30,
            log_rotation="00:00",
            log_max_file_size="50 MB",
        )

        try:
            with (
                patch.object(system_setting_service.system_setting_repository, "set_value", new=AsyncMock(side_effect=fake_set_value),
                ),
                patch.object(system_setting_service.system_setting_repository, "get_value", new=AsyncMock(side_effect=fake_get_value),
                ),
                patch(
                    "app.services.system_setting_service.log_manager.setup_logger",
                ) as setup_logger_mock,
            ):
                data = await system_setting_service.update_logging_settings(payload)

            self.assertEqual(saved_payload["log_retention_days"], 30)
            self.assertNotIn("logs_root", saved_payload)
            self.assertNotIn("log_enable_access_log", saved_payload)
            # RuntimeConfig 引用被替换 + logger force 重建钩子
            self.assertEqual(system_setting_service.runtime_config.logging.log_retention_days, 30)
            setup_logger_mock.assert_called_once_with(system_setting_service.runtime_config.logging, force=True)
            self.assertEqual(data["log_retention_days"], 30)
            self.assertNotIn("logs_root", data)
            self.assertNotIn("access_log_requires_restart", data)
        finally:
            system_setting_service.runtime_config.logging = LoggingRuntimeSettings()

    async def test_update_security_settings_normalizes_whitelist_and_applies_runtime_payload(self) -> None:
        saved_payload: dict = {}

        async def fake_set_value(*, key: str, value: dict, description: str | None = None):
            saved_payload.clear()
            saved_payload.update(value)
            return None

        async def fake_get_value(key: str, default=None):
            return saved_payload or default

        payload = SecuritySettingsUpdate(
            password_min_length=10,
            password_require_uppercase=True,
            password_require_lowercase=True,
            password_require_digits=True,
            password_require_special=False,
            rate_limit_enabled=True,
            rate_limit_max_requests=120,
            rate_limit_window_seconds=90,
            ip_whitelist="127.0.0.1\n192.168.1.10,127.0.0.1",
        )

        try:
            with (
                patch.object(system_setting_service.system_setting_repository, "set_value", new=AsyncMock(side_effect=fake_set_value),
                ),
                patch.object(system_setting_service.system_setting_repository, "get_value", new=AsyncMock(side_effect=fake_get_value),
                ),
                patch.object(system_setting_service.rate_limit_repository, "clear_all", new=AsyncMock()) as clear_all_mock,
            ):
                data = await system_setting_service.update_security_settings(payload)

            clear_all_mock.assert_awaited_once()

            self.assertEqual(saved_payload["ip_whitelist"], "127.0.0.1,192.168.1.10")
            # RuntimeConfig 引用被替换 + 限流桶清空钩子
            self.assertEqual(system_setting_service.runtime_config.security.password_min_length, 10)
            self.assertEqual(system_setting_service.runtime_config.security.rate_limit_max_requests, 120)
            self.assertEqual(system_setting_service.runtime_config.security.ip_whitelist, "127.0.0.1,192.168.1.10")
            self.assertEqual(data["ip_whitelist_items"], ["127.0.0.1", "192.168.1.10"])
        finally:
            system_setting_service.runtime_config.security = SecurityRuntimeSettings()

    def test_storage_settings_require_credentials_in_oss_mode(self) -> None:
        with self.assertRaises(PydanticValidationError):
            StorageSettingsUpdate(provider=StorageProvider.OSS)


class UploadServiceStorageModeTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_upload_to_oss_uses_local_storage_when_provider_is_local(self) -> None:
        storage_settings = {
            "provider": StorageProvider.LOCAL.value,
            "local_full_url": "",
        }

        with (
            patch.object(upload_service, "get_storage_settings", new=AsyncMock(return_value=storage_settings)),
            patch.object(
                upload_service.local_backend,
                "put",
                new=AsyncMock(return_value="/static/uploads/image/test.png"),
            ) as mock_local_put,
        ):
            result = await upload_service.upload_to_oss(b"binary-content", "test.png", "image")

        self.assertEqual(result, "/static/uploads/image/test.png")
        mock_local_put.assert_awaited_once_with(b"binary-content", "test.png", "image", storage_settings)

    async def test_upload_to_oss_rejects_incomplete_object_storage_config(self) -> None:
        storage_settings = {
            "provider": StorageProvider.OSS.value,
            "oss_access_key_id": "",
            "oss_access_key_secret": "",
            "oss_bucket_name": "",
            "oss_endpoint": "",
            "oss_bucket_domain": "",
            "local_full_url": "",
        }

        with (
            patch("app.services.storage_backends.OSS_AVAILABLE", True),
            patch.object(upload_service, "get_storage_settings", new=AsyncMock(return_value=storage_settings)),
        ):
            with self.assertRaisesRegex(HTTPException, "对象存储配置不完整"):
                await upload_service.upload_to_oss(b"binary-content", "test.png", "image")


class ApiCatalogFilterTestCase(unittest.TestCase):
    def test_skip_api_catalog_routes_are_excluded_from_api_metadata(self) -> None:
        router = APIRouter()

        async def dummy_dependency():
            return None

        @router.get("/visible", dependencies=[Depends(dummy_dependency)], summary="可见接口")
        async def visible_route():
            return None

        @router.get(
            "/hidden",
            dependencies=[Depends(dummy_dependency)],
            summary="隐藏接口",
            openapi_extra={"skip_api_catalog": True},
        )
        async def hidden_route():
            return None

        definitions = ApiRepository.build_route_definitions(router.routes, path_prefix="/api")
        paths = [item.path for item in definitions]

        self.assertIn("/api/visible", paths)
        self.assertNotIn("/api/hidden", paths)

    def test_routes_without_summary_are_rejected(self) -> None:
        router = APIRouter()

        async def dummy_dependency():
            return None

        @router.get("/missing-summary", dependencies=[Depends(dummy_dependency)])
        async def missing_summary_route():
            return None

        with self.assertRaisesRegex(ValueError, "must declare summary"):
            ApiRepository.build_route_definitions(router.routes)

    def test_create_app_rejects_routes_without_summary(self) -> None:
        original_register_routers = app_module.register_routers

        def fake_register_routers(app: FastAPI, prefix: str = "/api") -> None:
            original_register_routers(app, prefix=prefix)

            @app.get("/missing-summary")
            async def missing_summary_route():
                return None

        with patch("app.application.register_routers", side_effect=fake_register_routers):
            with self.assertRaisesRegex(ValueError, "must declare summary"):
                app_module.create_app()


if __name__ == "__main__":
    unittest.main()
