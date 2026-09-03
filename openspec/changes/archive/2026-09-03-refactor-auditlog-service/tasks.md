# Tasks: refactor-auditlog-service

> 实施注记：任务组 1-3 为原子批次（模型删方法、路由重写、调用方迁移必须同批完成）；批次末统一运行测试验证。

## 1. Repository 层

- [x] 1.1 新建 `app/repositories/audit_log_repository.py`：`AuditLogRepository(BaseRepository)`，平移 build_query_filter（→ `build_filter`）、游标分页查询（LIST/DETAIL 字段常量随入）、get_detail、soft_delete、batch_soft_delete、clear(days)、get_statistics、iter_for_export；删除统计方法内的函数级 import
- [x] 1.2 `AuditLog` 模型删除 `get_logs_statistics`/`batch_delete`/`get_logs_by_date_range`，`to_dict` 保留

## 2. Service 层

- [x] 2.1 新建 `app/services/audit_log_service.py`：`AuditLogService(audit_log_repository)`——list_logs（cursor 编解码 + 组装响应）、get_log_detail、delete_log、batch_delete_logs、clear_logs、get_statistics、prepare_export、write_export_csv（列名映射平移）、resolve_download_path（路径穿越校验）；EXPORT_DIR 常量；错误一律 RecordNotFoundError/InvalidParameterError

## 3. 路由重写与装配（原子批次）

- [x] 3.1 重写 `app/api/v1/auditlog/auditlog.py` 为薄路由：9 端点 `@inject` + service 注入；权限判断改 AuthorizationError；删 `from app.schemas.apis import *`；FileResponse 由 service 返回的 Path 构造
- [x] 3.2 `app/core/container.py` 注册 audit_log_repository/audit_log_service Singleton
- [x] 3.3 `app/application.py` wire modules 加入 auditlog 模块
- [x] 3.4 `app/core/overview.py:105` 改经 `container.audit_log_repository().get_statistics(days=7)`
- [x] 3.5 批次验证：容器可导入、全量 pytest

## 4. 测试

- [x] 4.1 新建 `app/tests/test_audit_log_service.py`：覆盖 cursor 往返/decode 失败、detail 404、batch 空列表、clear days 过滤构造、导出文件名、下载路径穿越拒绝（patch.object repository）
- [x] 4.2 `test_overview.py` patch 目标从 `app.core.overview.AuditLog.get_logs_statistics` 适配为新的 repository 调用路径
- [x] 4.3 全量 `uv run python -m pytest app/tests` 通过

## 5. 端到端验证

- [x] 5.1 serve 冒烟：登录 → auditlog/list 200（游标分页）→ detail 200/404 → statistics 200 → export 202 响应 + 文件生成 → download 200；rg 终验路由无 `from app.models` 残留
