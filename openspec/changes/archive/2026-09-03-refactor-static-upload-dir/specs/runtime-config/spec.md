## MODIFIED Requirements

### Requirement: 静态与热更配置的边界

系统 SHALL 以两个互斥的载体管理配置：`app/settings/config.py` 的 `Settings` 仅承载静态启动配置（env 加载，进程内不被任何代码赋值修改）；运行时可变配置 SHALL 仅持久化于 DB `system_setting` 表并经进程内 `RuntimeConfig`（容器 Singleton）提供读取。`DEBUG`、`LOGS_ROOT`、`LOG_ENABLE_ACCESS_LOG`、`TRUST_PROXY_HEADERS`、`TRUSTED_PROXY_IPS`、`LOCAL_UPLOAD_DIR`、`OSS_UPLOAD_DIR` MUST 归属静态配置。两个上传目录配置 MUST 在 `Settings` 构造期完成校验（strip、非空、禁止绝对路径与 `..` 段），非法值导致启动失败。

#### Scenario: 热更字段不在 Settings 中

- **WHEN** 检查 `app/settings/config.py` 的 `Settings` 类
- **THEN** 不存在 `APP_TITLE`、`PROJECT_NAME`、`APP_DESCRIPTION`、`NOTIFICATION_*`、`LOGIN_PAGE_IMAGE_*`、`LOG_RETENTION_DAYS`、`LOG_ROTATION`、`LOG_MAX_FILE_SIZE`、`PASSWORD_*`、`RATE_LIMIT_*`、`IP_WHITELIST` 字段及其派生 property

#### Scenario: settings 在进程生命周期内不被覆写

- **WHEN** 管理端更新任一设置组后检查 `settings` 对象
- **THEN** `Settings` 的所有字段值与进程启动时一致（无 `apply_*_settings` 类赋值路径存在）

#### Scenario: 上传目录为静态配置

- **WHEN** 检查 `Settings` 与 `StorageRuntimeSettings`
- **THEN** `LOCAL_UPLOAD_DIR`、`OSS_UPLOAD_DIR`（默认均 `uploads`）定义于 `Settings`；`StorageRuntimeSettings` 不含 `local_upload_dir`、`oss_upload_dir` 字段

#### Scenario: 非法目录值启动失败

- **WHEN** `.env` 将 `LOCAL_UPLOAD_DIR` 配置为空串、绝对路径（如 `/data`）或含 `..` 段的值后启动应用
- **THEN** Settings 构造期校验失败，进程启动报错退出（fail-fast），而非运行中表单报错

### Requirement: storage 配置内存化

`UploadService` SHALL 从 `RuntimeConfig.storage` 读取存储连接配置（`provider` 与 oss 凭证/连接共 7 字段），MUST NOT 在每次上传/列表/删除操作时查询 DB；存储设置更新 SHALL 同步刷新 `RuntimeConfig.storage`。上传目录相关路径（本地落盘子路径、本地 URL 前缀、OSS 对象前缀、`list_files` 列举前缀）SHALL 从静态 `Settings` 读取。URL 前缀派生逻辑 MUST 收敛于 `upload_service` 消费现场，响应契约 MUST NOT 含派生键 `local_url_prefix`。

#### Scenario: 上传不再逐次查库

- **WHEN** 连续执行两次文件上传
- **THEN** `system_setting` 表仅可能因设置更新被查询，上传路径读取内存中的 `RuntimeConfig.storage` 与静态 `settings` 目录值

#### Scenario: 目录读取不经过 RuntimeConfig

- **WHEN** 本地上传构造落盘路径与 URL、或 OSS 上传构造对象前缀
- **THEN** 目录值来自 `settings.LOCAL_UPLOAD_DIR` / `settings.OSS_UPLOAD_DIR`，与 `RuntimeConfig.storage` 无关

### Requirement: API 契约收紧

`ApplicationSettingsDetail` MUST NOT 包含 `debug` 字段；`LoggingSettingsDetail` MUST NOT 包含 `logs_root`、`log_enable_access_log`、`access_log_requires_restart` 字段；`StorageSettingsUpdate` 与 `StorageSettingsDetail` MUST NOT 包含 `local_upload_dir`、`oss_upload_dir` 字段，storage GET 响应 MUST NOT 含派生键 `local_url_prefix`；对应 Update schema 与 validator 同步收紧。其余字段名与语义 MUST 保持不变。

#### Scenario: 日志设置响应仅含热更参数

- **WHEN** 调用 `GET /api/v1/system_settings/logging`（管理员）
- **THEN** 响应含 `log_retention_days`、`log_rotation`、`log_max_file_size`，不含 `logs_root`、`log_enable_access_log`、`access_log_requires_restart`

#### Scenario: 应用设置响应不含 debug

- **WHEN** 调用 `GET /api/v1/system_settings/application`（管理员）
- **THEN** 响应不含 `debug` 字段

#### Scenario: 存储设置响应不含目录与派生键

- **WHEN** 调用 `GET /api/v1/system_settings/storage`（管理员）
- **THEN** 响应含 `provider`、`local_full_url`、`oss_access_key_id`、`oss_access_key_secret`、`oss_bucket_name`、`oss_endpoint`、`oss_bucket_domain` 共 7 键，不含 `local_upload_dir`、`oss_upload_dir`、`local_url_prefix`

#### Scenario: 存储设置更新忽略目录键

- **WHEN** 以含 `local_upload_dir` 键的请求体调用 `PUT /api/v1/system_settings/storage`（管理员）
- **THEN** 请求被 schema 忽略或拒绝，目录值不受影响（仅 `.env` 可变更目录）
