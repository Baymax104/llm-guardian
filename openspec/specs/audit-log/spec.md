# audit-log Specification

## Purpose
TBD - created by archiving change refactor-auditlog-service. Update Purpose after archive.
## Requirements
### Requirement: 审计日志域分层架构

审计日志域 SHALL 遵循 api → service → repository 分层：路由层仅做参数接收、权限判断与响应包装；业务编排位于 service；数据访问位于 repository。

#### Scenario: 路由层不直连 ORM

- **WHEN** 检查 `app/api/v1/auditlog/auditlog.py` 源码
- **THEN** 不存在 `from app.models` import，所有数据操作经注入的 `AuditLogService`

#### Scenario: service 经容器注入路由

- **WHEN** 审计日志路由端点执行
- **THEN** 通过 `Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])]` + `@inject` 获取实例，与容器 Singleton 为同一对象

### Requirement: 审计日志 API 契约保持

重构 SHALL NOT 改变既有 9 个端点的路径、方法、请求参数与响应结构。

#### Scenario: 游标分页行为不变

- **WHEN** 客户端携带历史游标请求 `/api/v1/auditlog/list`
- **THEN** 编解码算法与响应字段（data/total/page_size/has_more/next_cursor）与重构前一致

#### Scenario: CSV 导出与下载行为不变

- **WHEN** 调用 `/export` 后轮询 `/download/{filename}`
- **THEN** 文件名格式（auditlog_export_%Y%m%d%H%M%S.csv）、目录（./exports/auditlogs）、CSV 列与编码（utf-8-sig）与重构前一致

### Requirement: 模型类职责纯化

`AuditLog` 模型 SHALL NOT 承担查询/统计/批量删除类方法；此类逻辑 SHALL 位于 `AuditLogRepository`。

#### Scenario: 模型瘦身

- **WHEN** 检查 `app/models/admin.py` 的 AuditLog 类
- **THEN** `get_logs_statistics`/`batch_delete`/`get_logs_by_date_range` 类方法不存在，实例 `to_dict` 保留

#### Scenario: overview 统计调用迁移

- **WHEN** `core/overview.py` 需要日志统计
- **THEN** 经容器 `audit_log_repository().get_statistics()` 获取，不直连模型类方法

### Requirement: 领域异常替代 HTTP 异常

service 层 SHALL 使用 `RecordNotFoundError`/`InvalidParameterError` 表达业务错误，SHALL NOT 抛出 fastapi.HTTPException。

#### Scenario: 详情不存在

- **WHEN** 请求不存在的日志 ID
- **THEN** service 抛 RecordNotFoundError，经统一异常处理器返回 404

#### Scenario: 非法游标

- **WHEN** cursor 参数无法解码
- **THEN** service 抛 InvalidParameterError，返回 400

#### Scenario: 下载文件名路径穿越

- **WHEN** filename 包含 `..`、`/` 或 `\`
- **THEN** service 抛 InvalidParameterError，返回 400

### Requirement: 单元测试覆盖

审计域 service SHALL 具备单元测试，数据访问经 `patch.object` mock，不启动服务、不真实连库。

#### Scenario: service 单元测试

- **WHEN** 运行 `uv run python -m pytest app/tests/test_audit_log_service.py`
- **THEN** 覆盖列表游标、详情、删除、统计、导出与下载校验路径，全部通过

