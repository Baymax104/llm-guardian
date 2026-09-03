# core-slimming Specification

## Purpose
TBD - created by archiving change refactor-core-slimming. Update Purpose after archive.
## Requirements
### Requirement: 数据访问经 repository 层

core/ 与 service 层 SHALL 通过 repository 访问 ORM 模型，不出现 `Model.filter`/`Model.create`/`Model.all` 等直连调用。

#### Scenario: 限流桶访问收编

- **WHEN** 认证链路执行限流（过期桶清理、桶获取、原子自增）或安全配置更新清空桶
- **THEN** 全部经 `RateLimitRepository` 原语完成，`auth.py` 与 `system_setting_service.py` 无 `RateLimitBucket` import

#### Scenario: 审计中间件落库经 repository

- **WHEN** 审计中间件在后台任务中写入请求日志
- **THEN** 通过 `audit_log_repository.create` 完成，middleware 无 `AuditLog` ORM import

### Requirement: 审计中间件单一职责

`HttpAuditLogMiddleware` SHALL 只承担配置持有与请求调度；采集、脱敏、序列化、审计数据组装 SHALL 由 `app/core/audit_capture.py` 纯函数承载。

#### Scenario: 采集逻辑模块化

- **WHEN** 需要脱敏请求参数、解析请求体、提取响应体或组装审计数据
- **THEN** 对应 `audit_capture` 模块函数可独立调用，行为与重构前逐字一致（脱敏键集合、截断阈值、路由 summary 匹配）

#### Scenario: 中间件行为回归

- **WHEN** 服务处理带 JSON 体的 POST 请求与流式响应
- **THEN** 审计日志记录的 `request_args` 脱敏字段、`response_body` 跳过行为与重构前一致

### Requirement: 配置 service 无 HTTP 应用依赖

`system_setting_service` SHALL 不 import `fastapi`；应用实例元数据的应用 SHALL 由装配桥接模块完成。

#### Scenario: 元数据读取与应用分离

- **WHEN** lifespan 启动加载或 application 设置更新成功
- **THEN** service 通过 `get_app_metadata()` 返回 `ApplicationRuntimeSettings`，由 `apply_runtime_app_metadata(app, application)` 写入 app 实例（title/description/openapi_schema）

### Requirement: 领域数据归位

菜单树导航定义 SHALL 位于 `app/services/`，`app/core/` 仅保留框架装配与基础设施。

#### Scenario: navigation 迁移

- **WHEN** bootstrap 播种默认角色菜单或 auth/role service 解析菜单
- **THEN** 从 `app.services.navigation` import，函数行为零变化

#### Scenario: 单元与回归测试全绿

- **WHEN** 运行 `uv run python -m pytest app/tests`
- **THEN** 全部通过（109 基线 + 新增 repository 用例），无跳过

