# runtime-config Specification

## Purpose
TBD - created by archiving change refactor-config-separation. Update Purpose after archive.
## Requirements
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

### Requirement: bootstrap 幂等播种出厂默认

`bootstrap` 命令与 `db seed` 子命令 SHALL 对 `system_setting` 表的 4 个 key（application_config、logging_config、security_config、storage_config）执行幂等播种：仅当 key 不存在时写入出厂默认值。`APP_ENV=prod` 时日志组种子 MUST 采用生产值（retention=30、rotation="00:00"、max_file_size="50 MB"）。出厂默认 MUST 定义于 `RuntimeConfig` 子模型 Field（单一来源），其中 `RATE_LIMIT_MAX_REQUESTS` 默认 1000。

#### Scenario: 全新环境首次 bootstrap

- **WHEN** 在空数据库上运行 `uv run python -m app bootstrap`
- **THEN** `system_setting` 表新增 4 条记录，值等于出厂默认（生产环境日志组为生产值）

#### Scenario: 重复 bootstrap 不覆盖已有修改

- **WHEN** 管理端修改安全设置落库后再次运行 `bootstrap`
- **THEN** 4 个 key 的已有值保持不变（含用户修改）

### Requirement: lifespan 加载 RuntimeConfig

应用启动的 lifespan 阶段 SHALL 从 DB 加载 4 个配置 key 至 `RuntimeConfig`（读时与出厂默认合并，缺失字段取默认），加载失败 MUST 使启动失败。CLI 数据库命令（`db upgrade` 等） MUST NOT 触发该加载。

#### Scenario: 启动后配置可用

- **WHEN** serve 启动完成 lifespan
- **THEN** `container.runtime_config()` 返回的聚合已填充 DB 值，且为容器 Singleton（多处解析同一实例）

#### Scenario: DB 记录缺新字段时读默认

- **WHEN** DB 中 `security_config` 记录缺少新版本新增的字段键
- **THEN** 该字段读取结果为新字段的出厂默认值（读时合并兜底）

### Requirement: 管理端更新为原子写

`SystemSettingService.update_*` SHALL 按「schema 校验 → DB `set_value` → 构造新子模型整体替换 `RuntimeConfig` 引用 → refresh 钩子」顺序执行；DB 写失败时内存状态 MUST NOT 改变。安全设置更新后 SHALL 清空 `RateLimitBucket` 表（保留现有语义）。

#### Scenario: 更新安全设置即时生效且持久化

- **WHEN** 管理端提交新的 IP 白名单
- **THEN** DB `security_config` 已更新，`RuntimeConfig.security` 为新值，限流桶被清空，后续鉴权请求按新白名单判定

#### Scenario: DB 写失败不影响内存

- **WHEN** `set_value` 抛出异常
- **THEN** `RuntimeConfig` 保持旧值，端点返回错误响应

### Requirement: 出厂默认单一来源

出厂默认值 SHALL 仅定义于 `app/schemas/runtime_config.py` 的子模型 Field default；种子与读时合并 MUST 从默认构造实例取值，MUST NOT 从 `settings` 运行时状态取值。

#### Scenario: 种子值与模型默认一致

- **WHEN** 全新环境 bootstrap 后读取 `application_config` 记录
- **THEN** 记录值等于 `ApplicationRuntimeSettings().model_dump()`

### Requirement: 热更配置即时生效

以下消费点 SHALL 读取 `RuntimeConfig` 引用，更新后无需重启即时生效：密码策略（`app/utils/password.py`）、IP 白名单与限流参数（AuthControl）、应用元数据（`app_meta` 端点、`app.title`、overview）。`app_meta` 响应结构 MUST 保持不变（数据源切换不改变字段集）。

#### Scenario: 密码策略热更生效

- **WHEN** 管理端将密码最小长度改为 12 后创建 10 位密码的用户
- **THEN** 创建被密码策略校验拒绝

#### Scenario: 限流参数热更生效

- **WHEN** 管理端下调 `rate_limit_max_requests` 后持续请求受保护端点
- **THEN** 超过新阈值的请求返回限流错误（无需重启）

### Requirement: AuthControl 实例化与配置注入

`AuthControl` SHALL 改造为实例类并注册为容器 Singleton（构造注入 `RuntimeConfig`），白名单/限流读取 `runtime_config.security`，代理相关读取静态 `settings`；类属性快照与 `initialize()` 方法 MUST 删除。`CurrentUser`/`RequirePermission` 别名 MUST 继续可用（绑定容器实例方法），既有测试 patch 目标（`app.core.dependency` 模块级 repo 名字）MUST 保持有效。

#### Scenario: 鉴权链使用注入配置

- **WHEN** 已登录用户携带有效 token 访问受保护端点
- **THEN** 鉴权经由容器实例的 `is_authed` 完成，白名单判定读取 `RuntimeConfig.security.ip_whitelist`，行为与改造前一致

#### Scenario: 更新白名单后立即影响访问控制

- **WHEN** 管理端将当前客户端 IP 移出白名单
- **THEN** 该 IP 的后续请求被拒绝（无需重启或刷新调用）

### Requirement: 日志配置的静态目录与热更参数

日志目录 SHALL 恒由静态 `settings.logs_path` 决定；`log_retention_days`、`log_rotation`、`log_max_file_size` 三项为热更参数，更新后经 `log_manager.setup_logger(force=True)` 重建 sink 生效。日志级别 SHALL 恒由静态 `DEBUG` 决定，MUST NOT 随 DB 配置变化。`log_manager` 模块级单例及其 patch 点 MUST 保留。

#### Scenario: 更新日志保留天数即时生效

- **WHEN** 管理端修改 `log_retention_days` 并保存
- **THEN** logger 以新配置重建（force=True），后续日志文件按新 retention 管理

#### Scenario: 日志目录不受热更影响

- **WHEN** 尝试通过任一 API 修改日志目录
- **THEN** 不存在该配置项（`LoggingSettingsDetail` 无 `logs_root` 字段），目录仅随 env `LOGS_ROOT` 于重启时变更

### Requirement: storage 配置内存化

`UploadService` SHALL 从 `RuntimeConfig.storage` 读取存储连接配置（`provider` 与 oss 凭证/连接共 7 字段），MUST NOT 在每次上传/列表/删除操作时查询 DB；存储设置更新 SHALL 同步刷新 `RuntimeConfig.storage`。上传目录相关路径（本地落盘子路径、本地 URL 前缀、OSS 对象前缀、`list_files` 列举前缀）SHALL 从静态 `Settings` 读取。URL 前缀派生逻辑 MUST 收敛于 `upload_service` 消费现场，响应契约 MUST NOT 含派生键 `local_url_prefix`。

#### Scenario: 上传不再逐次查库

- **WHEN** 连续执行两次文件上传
- **THEN** `system_setting` 表仅可能因设置更新被查询，上传路径读取内存中的 `RuntimeConfig.storage` 与静态 `settings` 目录值

#### Scenario: 目录读取不经过 RuntimeConfig

- **WHEN** 本地上传构造落盘路径与 URL、或 OSS 上传构造对象前缀
- **THEN** 目录值来自 `settings.LOCAL_UPLOAD_DIR` / `settings.OSS_UPLOAD_DIR`，与 `RuntimeConfig.storage` 无关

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

### Requirement: 升级兼容与回滚安全

已有 DB 配置记录的部署升级后 MUST 无缝继续使用（读时合并）；回滚到旧代码后旧代码 MUST 能以既有 merge 逻辑正常读取新格式 payload（缺失键由旧默认兜底）。

#### Scenario: 已有记录部署升级

- **WHEN** 部署已存在 `application_config`（含 `debug` 键）的环境升级到新版本
- **THEN** 读取时 `debug` 键被忽略，其余值正常生效

#### Scenario: 回滚后旧代码兼容

- **WHEN** 升级并播种 `storage_config` 后回滚到旧版本代码
- **THEN** 旧版 `get_runtime_storage_settings` 直读该记录正常工作

### Requirement: 应用标识代理调用地址配置

应用标识配置组（`application_config`）SHALL 新增 `proxy_base_url` 字段：出厂默认空串；更新时 SHALL 去除首尾空白与尾部 `/`，非空值 MUST 以 `http://` 或 `https://` 开头，否则拒绝；已有 DB 记录无需迁移（读路径 merge 出厂默认自动补空串）。`GET /api/v1/base/app_meta` 响应 SHALL 携带该字段（随 `ApplicationRuntimeSettings` 全量输出）。

#### Scenario: 管理员设置代理调用地址

- **WHEN** 管理员在应用标识表单提交 `proxy_base_url = "https://api.example.com/"`
- **THEN** 保存成功，回显值为 `https://api.example.com`（尾部斜杠被去除），`app_meta` 响应携带该值

#### Scenario: 非法值被拒绝

- **WHEN** 提交 `proxy_base_url = "ftp://example.com"` 或 `"api.example.com"`
- **THEN** 返回 422 校验错误，原值不变

#### Scenario: 留空保持回退行为

- **WHEN** `proxy_base_url` 为空串
- **THEN** `app_meta` 返回空串，接入信息弹窗回退使用前端页面 origin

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

