"""运行时配置模型（热更新配置的单一权威默认值来源）。

四个 frozen pydantic 子模型分别对应 DB ``system_setting`` 表的 4 个 key，
出厂默认值唯一来源 = 各子模型的 Field default。进程内经 ``RuntimeConfig``
聚合类（容器 Singleton）暴露，更新时整体替换子模型引用。
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ApplicationRuntimeSettings(BaseModel):
    """应用级运行时配置（DB key: application_config）。"""

    model_config = ConfigDict(frozen=True)

    app_title: str = Field(default="React FastAPI Admin", description="应用标题")
    project_name: str = Field(default="React FastAPI Admin", description="项目名称")
    app_description: str = Field(default="React FastAPI Admin Description", description="应用描述")
    login_page_image_url: str = Field(default="", description="登录页展示图片地址")
    login_page_image_mode: str = Field(default="contain", description="登录页图片显示模式")
    login_page_image_zoom: float = Field(default=1.0, ge=1.0, le=3.0, description="登录页图片缩放比例")
    login_page_image_position_x: float = Field(default=50.0, ge=0.0, le=100.0, description="登录页图片水平位置百分比")
    login_page_image_position_y: float = Field(default=50.0, ge=0.0, le=100.0, description="登录页图片垂直位置百分比")
    notification_position: str = Field(default="top-right", description="前端通知显示位置")
    notification_duration: int = Field(default=4000, ge=1000, le=60000, description="前端通知显示时长（毫秒）")
    notification_visible_toasts: int = Field(default=3, ge=1, le=10, description="前端同时显示通知数量")
    proxy_base_url: str = Field(default="", description="代理调用对外 Base URL；空串表示回退前端页面 origin")
    timezone: str = Field(default="Asia/Shanghai", description="系统展示时区（IANA 名称）")


class LoggingRuntimeSettings(BaseModel):
    """日志运行时配置（DB key: logging_config）。

    注意：日志目录（LOGS_ROOT）与访问日志开关（LOG_ENABLE_ACCESS_LOG）为
    静态启动配置，存于 Settings，不在本模型中。
    """

    model_config = ConfigDict(frozen=True)

    log_retention_days: int = Field(default=7, ge=1, le=3650, description="日志保留天数")
    log_rotation: str = Field(default="1 day", description="日志轮转周期")
    log_max_file_size: str = Field(default="10 MB", description="单个日志文件最大大小")


class SecurityRuntimeSettings(BaseModel):
    """安全运行时配置（DB key: security_config）。"""

    model_config = ConfigDict(frozen=True)

    password_min_length: int = Field(default=8, ge=6, le=72, description="密码最小长度")
    password_require_uppercase: bool = Field(default=True, description="是否要求大写字母")
    password_require_lowercase: bool = Field(default=True, description="是否要求小写字母")
    password_require_digits: bool = Field(default=True, description="要求数字")
    password_require_special: bool = Field(default=True, description="要求特殊字符")
    rate_limit_enabled: bool = Field(default=True, description="是否启用请求限流")
    rate_limit_max_requests: int = Field(default=1000, ge=1, le=100000, description="时间窗口内最大请求数")
    rate_limit_window_seconds: int = Field(default=60, ge=1, le=86400, description="时间窗口秒数")
    ip_whitelist: str = Field(default="", description="IP 白名单（逗号分隔）")

    @property
    def ip_whitelist_items(self) -> list[str]:
        """归一化后的 IP 白名单列表。"""
        if not self.ip_whitelist:
            return []
        return [item.strip() for item in self.ip_whitelist.split(",") if item.strip()]


class StorageRuntimeSettings(BaseModel):
    """存储运行时配置（DB key: storage_config）。

    注意：上传目录（LOCAL_UPLOAD_DIR / OSS_UPLOAD_DIR）为静态启动配置，
    存于 Settings，不在本模型中。
    """

    model_config = ConfigDict(frozen=True)

    provider: str = Field(default="local", description="存储模式（local/oss）")
    local_full_url: str = Field(default="", description="本地完整访问地址")
    oss_access_key_id: str = Field(default="", description="OSS AccessKey ID")
    oss_access_key_secret: str = Field(default="", description="OSS AccessKey Secret")
    oss_bucket_name: str = Field(default="", description="OSS Bucket 名称")
    oss_endpoint: str = Field(default="", description="OSS Endpoint")
    oss_bucket_domain: str = Field(default="", description="OSS 自定义域名")


class RuntimeConfig:
    """运行时配置聚合（容器 Singleton）。

    持有 4 个不可变子模型的引用；更新 = 构造新子模型后整体替换引用
    （asyncio 单线程下引用替换原子，消费点读到的始终是完整一代配置）。
    初始状态为出厂默认实例，由 lifespan 加载 DB 后填充。
    """

    def __init__(self) -> None:
        self.application: ApplicationRuntimeSettings = ApplicationRuntimeSettings()
        self.logging: LoggingRuntimeSettings = LoggingRuntimeSettings()
        self.security: SecurityRuntimeSettings = SecurityRuntimeSettings()
        self.storage: StorageRuntimeSettings = StorageRuntimeSettings()
