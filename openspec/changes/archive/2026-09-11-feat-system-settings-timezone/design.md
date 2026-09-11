# Design: feat-system-settings-timezone

## Context

- 系统设置链路（1.1 已建立）：`ApplicationRuntimeSettings`（runtime_config.py）出厂默认 → SystemSetting key-value JSON 覆盖（读时 merge、写原子替换）→ `/base/app_meta` 免登录下发 `runtime_config.application.model_dump()`；设置保存走 multipart FormData，路由 `APPLICATION_TEXT_FIELDS` 常量列表提字段（新字段必须加入，否则静默丢值——1.1 已踩坑修复）。
- environment 现状：数据源 `settings.APP_ENV`（环境变量，内部保留）；消费点三处——`overview_service.py:158`（/base/overview 下发）、`system_setting_service.py:94`（设置回显）+ `schemas/system_settings.py:128`（Update 必填）、`application.py:113`（内部）；前端 Dashboard 环境 Badge、SystemSettings 控件/统计卡。
- 时间存储：`TimestampMixin` created_at 为 naive 本地时间（无 tzinfo）；前端 `new Date(iso)` 按浏览器本地解析。

## Goals / Non-Goals

- Goals：时区配置项全链路（设置 → app_meta → 仪表盘明细列格式化）；「当前环境」从用户可见面全删；Base URL 板块归位。
- Non-Goals：其他页面（审计日志等）时间展示统一迁移（后续版本）；后端带偏移时间下发；时区影响后端日志/调度语义。

## Decisions

### D1. timezone 配置项（沿用 Base URL 全套先例）

`ApplicationRuntimeSettings.timezone: str = "Asia/Shanghai"`；schema 新增 `timezone` 文本字段（trim、非空；IANA 合法性由前端 Select 限制，后端仅非空校验——与 Base URL 的 http/https 校验粒度对齐：配置面给约束，不重复实现 tz 数据库）；`APPLICATION_TEXT_FIELDS` 加入 `timezone`；`/base/app_meta` 自动随 model_dump 下发。

### D2. environment 全删（用户可见面）

- 删 `ApplicationSettingsUpdate.environment` 与 `system_setting_service.get_application_settings` 回显中的 environment（保存后 DB 覆盖块不再含该键，运行时值仍来自出厂默认/环境变量，内部行为不变）。
- 删 `overview_service.py:158` 的 environment 下发（/base/overview 响应瘦身）。
- `settings.APP_ENV` 与 `application.py:113` 内部用途保留不动。
- 前端删 SystemSettings 控件/统计卡/FormValues 字段/回填/append、Dashboard 环境 Badge、types 中两处 environment。

### D3. 时区 Select（前端）

- 选项：`Intl.supportedValuesOf('timeZone')`（运行环境不支持时回退常用列表）。
- 展示：`Asia/Shanghai (GMT+8)` 形式——偏移用 `Intl.DateTimeFormat('en-US', { timeZone, timeZoneName: 'shortOffset' })` 提取。
- 默认值 `Asia/Shanghai`；受控 Select，保存走 FormData `timezone` 字段。

### D4. 仪表盘明细时间列消费时区

`Home` 页 `formatDateTime` 改为：`new Date(value)` 解析后用 `Intl.DateTimeFormat('zh-CN', { timeZone: appMeta.timezone, dateStyle: 'short', timeStyle: 'medium' })` 输出（保持 YYYY/M/D HH:mm:ss 风格）。`useAppMeta()` 已有 hook；设置保存后 `APP_META_UPDATED_EVENT` 广播自动刷新。

### D5. 已知限制（记录不解决）

naive 存储 + 浏览器本地解析 + 配置时区输出：当浏览器时区 ≠ 服务器时区时，展示时间与配置时区的真实时刻存在偏移。彻底方案需后端统一带偏移下发（isoformat+tz），列为后续版本。单机自部署（当前目标场景）下三者通常一致，无实际偏差。

## Risks / Trade-offs

- `Intl.supportedValuesOf` 需较新运行时（Chrome 93+）：本项目管理台浏览器门槛可接受，且提供回退列表。
- environment 删除是接口行为变更：OpenAPI/前端同步改，Apifox 目录后续统一刷新。

## Migration Plan

无迁移。DB 中旧 application 配置块若残留 environment 键，读时 merge 多余键无副作用（pydantic 忽略），无需清洗。

## Open Questions

无。
