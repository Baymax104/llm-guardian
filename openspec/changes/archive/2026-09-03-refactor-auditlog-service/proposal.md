# Proposal: refactor-auditlog-service

## Why

架构评审（P1-2）发现审计日志域是 api 层最大的分层缺口：`app/api/v1/auditlog/auditlog.py` 370 行、9 个端点全部直连 `AuditLog` ORM——查询构造（build_query_filter）、游标分页、软删、统计、CSV 导出（文件 IO + 列名映射 + 后台任务）全部长在路由层。后果：

- 审计域业务无法复用（`core/overview.py` 被迫直连 ORM 重复查询）
- 无法单元测试（无 service 边界可 mock）
- 模型类混入查询类方法（`AuditLog.get_logs_statistics`/`batch_delete`），模型承担仓储职责
- 路由层职责不清（表示层 + 业务层 + 持久层三合一）

## What Changes

1. 新建 `app/repositories/audit_log_repository.py`：`AuditLogRepository`（继承 BaseRepository）——查询构造、游标分页、详情、软删/批量软删/按天清理、统计、导出行迭代
2. 新建 `app/services/audit_log_service.py`：`AuditLogService`——业务编排（游标编解码、导出文件管理、CSV 写出）；错误使用领域异常（RecordNotFoundError/InvalidParameterError）
3. `app/api/v1/auditlog/auditlog.py` 重写为薄路由：`@inject` + `Annotated[AuditLogService, Depends(Provide[Container.audit_log_service])]`；端点路径、请求/响应契约完全不变
4. `AuditLog` 模型瘦身：删除 `get_logs_statistics`/`batch_delete`/`get_logs_by_date_range`（最后一个是死代码），查询逻辑归位 repository
5. `app/core/overview.py` 的 `AuditLog.get_logs_statistics` 调用改为经容器取 `audit_log_repository`（任务 3 将整体迁移，此处最小过渡）
6. 容器注册 2 个新 Singleton；wire 模块加入 auditlog
7. 新增 `app/tests/test_audit_log_service.py` 单元测试；`test_overview.py` patch 目标适配

### 不变的部分（Non-Goals）

- 权限判断保持现状（路由内联 `is_superuser`）——权限模型收敛是独立任务
- `HttpAuditLogMiddleware` 写入路径不动（任务 5 处理）
- API 路径/请求参数/响应结构零变化（前端与 Apifox 契约不变）

## Impact

- 新增文件：repository、service、测试（3 个）
- 修改：auditlog 路由（重写为薄壳）、container.py、application.py（wire）、models/admin.py（删 3 个类方法）、core/overview.py（1 处调用）、test_overview.py（patch 目标）
- 风险低：无 schema/迁移变更，无接口契约变化；CSV 导出后台任务行为保持
