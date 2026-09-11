## MODIFIED Requirements

### Requirement: 概览 API 契约保持

重构 SHALL NOT 改变 `/api/v1/base/overview` 的路径与响应顶层结构；`system` 组 MUST NOT 包含 `environment` 键（运行环境仅供内部使用）。

#### Scenario: 响应结构不变

- **WHEN** 调用 `/api/v1/base/overview`
- **THEN** 响应包含 summary（5 项计数）、system（app_title/version/database 等，不含 environment）、audit_trend、charts（module_activity/status_distribution）、recent_activities，顶层字段与重构前一致
