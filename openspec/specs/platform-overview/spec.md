# platform-overview Specification

## Purpose
TBD - created by archiving change refactor-overview-service. Update Purpose after archive.
## Requirements
### Requirement: 平台概览分层架构

平台概览 SHALL 由 `OverviewService`（services 层）编排，数据访问经 repository，SHALL NOT 直连 ORM 模型，SHALL NOT 位于 core/ 装配层。

#### Scenario: service 经 repository 取数

- **WHEN** 检查 `app/services/overview_service.py`
- **THEN** 不存在 `from app.models` import；统计计数与日志查询经注入的 4 个 repository 方法

#### Scenario: core 层不再承载概览业务

- **WHEN** 检查 `app/core/`
- **THEN** `overview.py` 文件不存在

#### Scenario: app_title 经构造注入

- **WHEN** OverviewService 组装 system 元数据
- **THEN** app_title 读 `runtime_config.application`（构造注入的 RuntimeConfig），模块内无容器延迟 import

### Requirement: AuthService 职责纯化

`AuthService` SHALL NOT 承担平台概览职责。

#### Scenario: 转发壳删除

- **WHEN** 检查 `app/services/auth_service.py`
- **THEN** `get_platform_overview` 方法与 overview 相关 import 不存在

### Requirement: 概览 API 契约保持

重构 SHALL NOT 改变 `/api/v1/base/overview` 的路径与响应顶层结构；`system` 组 MUST NOT 包含 `environment` 键（运行环境仅供内部使用）。

#### Scenario: 响应结构不变

- **WHEN** 调用 `/api/v1/base/overview`
- **THEN** 响应包含 summary（5 项计数）、system（app_title/version/database 等，不含 environment）、audit_trend、charts（module_activity/status_distribution）、recent_activities，顶层字段与重构前一致

### Requirement: 单元测试覆盖

OverviewService SHALL 具备单元测试，repository 经 patch.object mock。

#### Scenario: 测试适配后全绿

- **WHEN** 运行全量 `uv run python -m pytest app/tests`
- **THEN** 概览契约断言与图表聚合断言全部通过

