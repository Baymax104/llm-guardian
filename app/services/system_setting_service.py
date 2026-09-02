from __future__ import annotations

from fastapi import FastAPI

from app.models import RateLimitBucket
from app.repositories.system_setting_repository import SystemSettingRepository
from app.schemas.runtime_config import (
    ApplicationRuntimeSettings,
    LoggingRuntimeSettings,
    RuntimeConfig,
    SecurityRuntimeSettings,
    StorageRuntimeSettings,
)
from app.schemas.system_settings import (
    ApplicationSettingsDetail,
    ApplicationSettingsUpdate,
    LoggingSettingsDetail,
    LoggingSettingsUpdate,
    SecuritySettingsDetail,
    SecuritySettingsUpdate,
    StorageSettingsDetail,
    StorageSettingsUpdate,
)
from app.settings import settings
from app.utils.log_control import log_manager


class SystemSettingService:
    """运行时配置服务：DB 为唯一权威源，进程内经 RuntimeConfig 暴露。

    - 读路径：DB payload 读时 merge 出厂默认（兜底新字段）
    - 写路径：DB 写成功 → 原子替换 RuntimeConfig 子模型引用 → refresh 钩子
    """

    APPLICATION_SETTING_KEY = "application_config"
    APPLICATION_SETTING_DESCRIPTION = "应用配置"
    LOGGING_SETTING_KEY = "logging_config"
    LOGGING_SETTING_DESCRIPTION = "日志配置"
    SECURITY_SETTING_KEY = "security_config"
    SECURITY_SETTING_DESCRIPTION = "安全配置"
    STORAGE_SETTING_KEY = "storage_config"
    STORAGE_SETTING_DESCRIPTION = "存储配置"

    def __init__(self, system_setting_repository: SystemSettingRepository, runtime_config: RuntimeConfig) -> None:
        self.system_setting_repository = system_setting_repository
        self.runtime_config = runtime_config

    # ------------------------------------------------------------------
    # 默认 payload（出厂默认唯一来源 = RuntimeConfig 子模型 Field default）
    # ------------------------------------------------------------------

    def build_default_application_payload(self) -> dict:
        return ApplicationRuntimeSettings().model_dump()

    def build_default_logging_payload(self) -> dict:
        return LoggingRuntimeSettings().model_dump()

    def build_seed_logging_payload(self) -> dict:
        """日志组种子值：生产环境直接采用生产值（读路径不做隐式覆盖）。"""
        if settings.is_production:
            return LoggingRuntimeSettings(
                log_retention_days=30,
                log_rotation="00:00",
                log_max_file_size="50 MB",
            ).model_dump()
        return LoggingRuntimeSettings().model_dump()

    def build_default_security_payload(self) -> dict:
        return SecurityRuntimeSettings().model_dump()

    def build_default_storage_payload(self) -> dict:
        return StorageRuntimeSettings().model_dump()

    @staticmethod
    def build_local_url_prefix(local_upload_dir: str) -> str:
        return f"/static/{local_upload_dir.strip('/')}"

    # ------------------------------------------------------------------
    # Detail 构造（读时 merge 兜底）
    # ------------------------------------------------------------------

    def build_storage_detail(self, payload: dict | None = None) -> StorageSettingsDetail:
        merged_payload = {**self.build_default_storage_payload(), **(payload or {})}
        normalized_payload = StorageSettingsUpdate(**merged_payload).model_dump()
        return StorageSettingsDetail(
            **normalized_payload,
            local_url_prefix=self.build_local_url_prefix(normalized_payload["local_upload_dir"]),
        )

    def build_application_detail(self, payload: dict | None = None) -> ApplicationSettingsDetail:
        merged_payload = {**self.build_default_application_payload(), **(payload or {})}
        normalized_payload = ApplicationSettingsUpdate(**merged_payload).model_dump()
        return ApplicationSettingsDetail(
            **normalized_payload,
            environment=settings.APP_ENV,
        )

    def build_logging_detail(self, payload: dict | None = None) -> LoggingSettingsDetail:
        merged_payload = {**self.build_default_logging_payload(), **(payload or {})}
        normalized_payload = LoggingSettingsUpdate(**merged_payload).model_dump()
        return LoggingSettingsDetail(**normalized_payload)

    def build_security_detail(self, payload: dict | None = None) -> SecuritySettingsDetail:
        merged_payload = {**self.build_default_security_payload(), **(payload or {})}
        normalized_payload = SecuritySettingsUpdate(**merged_payload).model_dump()
        ip_whitelist = normalized_payload["ip_whitelist"]
        return SecuritySettingsDetail(
            **normalized_payload,
            ip_whitelist_items=[item.strip() for item in ip_whitelist.split(",") if item.strip()],
        )

    # ------------------------------------------------------------------
    # 加载与播种
    # ------------------------------------------------------------------

    async def load_runtime_config(self) -> bool:
        """从 DB 加载 4 组配置到 RuntimeConfig（读时 merge 出厂默认）。

        :return: 日志组是否与出厂默认不同（供调用方决定是否 force 重建 logger）。
        """
        application_payload = await self.system_setting_repository.get_value(self.APPLICATION_SETTING_KEY, default=None)
        logging_payload = await self.system_setting_repository.get_value(self.LOGGING_SETTING_KEY, default=None)
        security_payload = await self.system_setting_repository.get_value(self.SECURITY_SETTING_KEY, default=None)
        storage_payload = await self.system_setting_repository.get_value(self.STORAGE_SETTING_KEY, default=None)

        self.runtime_config.application = ApplicationRuntimeSettings(
            **{**self.build_default_application_payload(), **(application_payload or {})}
        )
        logging_settings = LoggingRuntimeSettings(**{**self.build_default_logging_payload(), **(logging_payload or {})})
        self.runtime_config.logging = logging_settings
        self.runtime_config.security = SecurityRuntimeSettings(
            **{**self.build_default_security_payload(), **(security_payload or {})}
        )
        self.runtime_config.storage = StorageRuntimeSettings(**{**self.build_default_storage_payload(), **(storage_payload or {})})
        return logging_settings != LoggingRuntimeSettings()

    async def ensure_defaults(self) -> None:
        """幂等播种 4 个配置 key：仅缺失时写入，绝不覆盖已有记录。"""
        seed_specs: dict[str, tuple[str, "function[[], dict]"]] = {
            self.APPLICATION_SETTING_KEY: (self.APPLICATION_SETTING_DESCRIPTION, self.build_default_application_payload),
            self.LOGGING_SETTING_KEY: (self.LOGGING_SETTING_DESCRIPTION, self.build_seed_logging_payload),
            self.SECURITY_SETTING_KEY: (self.SECURITY_SETTING_DESCRIPTION, self.build_default_security_payload),
            self.STORAGE_SETTING_KEY: (self.STORAGE_SETTING_DESCRIPTION, self.build_default_storage_payload),
        }
        for key, (description, payload_builder) in seed_specs.items():
            existing = await self.system_setting_repository.get_by_key(key)
            if existing is None:
                await self.system_setting_repository.set_value(
                    key=key,
                    value=payload_builder(),
                    description=description,
                )

    # ------------------------------------------------------------------
    # App 元数据（FastAPI title/description 热更）
    # ------------------------------------------------------------------

    def apply_app_metadata(self, app: FastAPI | None = None) -> None:
        if app is None:
            return

        application = self.runtime_config.application
        app.title = application.app_title
        app.description = application.app_description
        app.openapi_schema = None

    # ------------------------------------------------------------------
    # 读路径（管理端展示 = DB 值 + 出厂默认 merge）
    # ------------------------------------------------------------------

    async def get_application_settings(self) -> dict:
        stored_payload = await self.system_setting_repository.get_value(self.APPLICATION_SETTING_KEY, default=None)
        return self.build_application_detail(stored_payload).model_dump()

    async def get_logging_settings(self) -> dict:
        stored_payload = await self.system_setting_repository.get_value(self.LOGGING_SETTING_KEY, default=None)
        return self.build_logging_detail(stored_payload).model_dump()

    async def get_security_settings(self) -> dict:
        stored_payload = await self.system_setting_repository.get_value(self.SECURITY_SETTING_KEY, default=None)
        return self.build_security_detail(stored_payload).model_dump()

    async def get_storage_settings(self) -> dict:
        stored_payload = await self.system_setting_repository.get_value(self.STORAGE_SETTING_KEY, default=None)
        return self.build_storage_detail(stored_payload).model_dump()

    # ------------------------------------------------------------------
    # 写路径（原子写：DB 成功 → 替换引用 → refresh 钩子；DB 失败内存不动）
    # ------------------------------------------------------------------

    async def update_application_settings(self, payload: ApplicationSettingsUpdate, *, app: FastAPI | None = None) -> dict:
        normalized_payload = payload.model_dump()
        await self.system_setting_repository.set_value(
            key=self.APPLICATION_SETTING_KEY,
            value=normalized_payload,
            description=self.APPLICATION_SETTING_DESCRIPTION,
        )
        self.runtime_config.application = ApplicationRuntimeSettings(**normalized_payload)
        self.apply_app_metadata(app)
        return await self.get_application_settings()

    async def update_logging_settings(self, payload: LoggingSettingsUpdate) -> dict:
        normalized_payload = payload.model_dump()
        await self.system_setting_repository.set_value(
            key=self.LOGGING_SETTING_KEY,
            value=normalized_payload,
            description=self.LOGGING_SETTING_DESCRIPTION,
        )
        self.runtime_config.logging = LoggingRuntimeSettings(**normalized_payload)
        log_manager.setup_logger(self.runtime_config.logging, force=True)
        return await self.get_logging_settings()

    async def update_security_settings(self, payload: SecuritySettingsUpdate) -> dict:
        normalized_payload = payload.model_dump()
        await self.system_setting_repository.set_value(
            key=self.SECURITY_SETTING_KEY,
            value=normalized_payload,
            description=self.SECURITY_SETTING_DESCRIPTION,
        )
        self.runtime_config.security = SecurityRuntimeSettings(**normalized_payload)
        # 安全配置变更后清空限流桶（沿用原 AuthControl.initialize 语义）。
        await RateLimitBucket.all().delete()
        return await self.get_security_settings()

    async def update_storage_settings(self, payload: StorageSettingsUpdate) -> dict:
        normalized_payload = payload.model_dump()
        await self.system_setting_repository.set_value(
            key=self.STORAGE_SETTING_KEY,
            value=normalized_payload,
            description=self.STORAGE_SETTING_DESCRIPTION,
        )
        self.runtime_config.storage = StorageRuntimeSettings(**normalized_payload)
        return await self.get_storage_settings()

    async def get_runtime_storage_settings(self) -> dict:
        """运行期存储配置（内存副本，消费点即时生效）。

        local_url_prefix 为派生键（由 local_upload_dir 计算），不落库也不进模型，
        在输出时补齐以保持与历史响应契约一致（10 键）。
        """
        payload = self.runtime_config.storage.model_dump()
        payload["local_url_prefix"] = self.build_local_url_prefix(payload["local_upload_dir"])
        return payload
