## MODIFIED Requirements

### Requirement: API 契约收紧

`ApplicationSettingsDetail` MUST NOT 包含 `debug` 字段与 `environment` 字段；`LoggingSettingsDetail` MUST NOT 包含 `logs_root`、`log_enable_access_log`、`access_log_requires_restart` 字段；`StorageSettingsUpdate` 与 `StorageSettingsDetail` MUST NOT 包含 `local_upload_dir`、`oss_upload_dir` 字段，storage GET 响应 MUST NOT 含派生键 `local_url_prefix`；对应 Update schema 与 validator 同步收紧。其余字段名与语义 MUST 保持不变。

#### Scenario: 日志设置响应仅含热更参数

- **WHEN** 调用 `GET /api/v1/system_settings/logging`（管理员）
- **THEN** 响应含 `log_retention_days`、`log_rotation`、`log_max_file_size`，不含 `logs_root`、`log_enable_access_log`、`access_log_requires_restart`

#### Scenario: 应用设置响应不含 debug 与 environment

- **WHEN** 调用 `GET /api/v1/system_settings/application`（管理员）
- **THEN** 响应不含 `debug` 字段，也不含 `environment` 字段（运行环境仅供内部日志使用，不再经设置面暴露）

#### Scenario: 应用设置更新忽略 environment

- **WHEN** 以含 `environment` 键的请求体调用应用设置更新（管理员）
- **THEN** 请求被 schema 忽略或拒绝，运行环境值不受影响（仅 `.env` 的 `APP_ENV` 可变更）

#### Scenario: 存储设置响应不含目录与派生键

- **WHEN** 调用 `GET /api/v1/system_settings/storage`（管理员）
- **THEN** 响应含 `provider`、`local_full_url`、`oss_access_key_id`、`oss_access_key_secret`、`oss_bucket_name`、`oss_endpoint`、`oss_bucket_domain` 共 7 键，不含 `local_upload_dir`、`oss_upload_dir`、`local_url_prefix`

#### Scenario: 存储设置更新忽略目录键

- **WHEN** 以含 `local_upload_dir` 键的请求体调用 `PUT /api/v1/system_settings/storage`（管理员）
- **THEN** 请求被 schema 忽略或拒绝，目录值不受影响（仅 `.env` 可变更目录）

## ADDED Requirements

### Requirement: 系统时区配置

应用标识配置组（`application_config`）SHALL 新增 `timezone` 字段：出厂默认 `Asia/Shanghai`；更新时 SHALL 去除首尾空白，空值 MUST 拒绝（值由前端 Select 限定为 IANA 时区名）。`GET /api/v1/base/app_meta` 响应 SHALL 携带该字段。系统设置页「运行与通知」板块 SHALL 提供时区 Select（`Intl.supportedValuesOf('timeZone')` 全量选项、默认 `Asia/Shanghai`、展示 GMT 偏移形式），「代理调用 Base URL」控件 SHALL 位于同一板块，「当前环境」控件与统计卡 SHALL 移除。仪表盘最近调用时间列 SHALL 按配置时区格式化（`Intl.DateTimeFormat` 以 `app_meta.timezone` 输出），其余页面时间展示本版本不迁移。

#### Scenario: 保存时区并在 app_meta 下发

- **WHEN** 管理员在运行与通知板块选择 `America/New_York` 并保存
- **THEN** 保存成功回显该值，`app_meta` 响应 `timezone` 为 `America/New_York`，仪表盘明细时间列刷新后按该时区输出

#### Scenario: 空时区被拒绝

- **WHEN** 提交 `timezone` 为空白字符串
- **THEN** 请求被拒绝并提示无效

#### Scenario: 未配置时回退默认

- **WHEN** 全新环境 bootstrap 后读取 `application_config`
- **THEN** `timezone` 为出厂默认 `Asia/Shanghai`，已有 DB 记录无需迁移（读路径 merge 自动补默认）
