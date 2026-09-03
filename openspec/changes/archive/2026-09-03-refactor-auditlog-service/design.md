# Design: refactor-auditlog-service

## Context

当前审计域 370 行业务全部在路由层。分层目标是 api（表示）→ service（编排）→ repository（持久）。仓库已有 BaseRepository 泛型基类与异常体系（RecordNotFoundError 404 / InvalidParameterError 400 / ValidationError 422），DI 容器统一装配。

## Goals

- 审计域补齐 service + repository 两层，路由只做参数接收与响应包装
- 模型类上的查询方法归位 repository
- 全程保持 API 契约与行为不变

## Non-Goals

- 不改权限模型（is_superuser 内联判断保持）
- 不动 HttpAuditLogMiddleware 与 overview 整体迁移（后续任务）
- 不引入新依赖

## Decisions

### D1 Repository 职责边界（纯数据访问）

`AuditLogRepository(BaseRepository[AuditLog, None, None])`：

- `build_filter(**filters) -> Q`：文本/数值/时间条件构造（自路由 build_query_filter 平移，签名不变）
- `list_page(q, cursor_q, page_size) -> tuple[int, list[dict]]`：count + 游标分页 values 查询（列表字段清单常量移至 repository）
- `get_detail(log_id) -> dict | None`
- `soft_delete(log_id) -> None` / `batch_soft_delete(ids) -> int` / `clear(days) -> int`
- `get_statistics(days) -> dict[str, int]`（自模型类方法平移，去掉函数内 import datetime 的坏味道）
- `iter_for_export(q) -> list[AuditLog]`
- `exists(log_id) -> bool`

泛型参数用 `None`（审计域无 Create/Update schema；BaseRepository 若约束泛型必填则显式传 None 并仅使用所需方法——实施时以实际基类签名为准）。

### D2 Service 职责边界（编排 + 协议）

`AuditLogService(audit_log_repository)`：

- `list_logs(...11 个过滤参数, page_size, cursor) -> dict`：内部编解码 cursor（base64+json 协议，decode 失败抛 InvalidParameterError），组装 total/data/has_more/next_cursor
- `get_log_detail(log_id) -> dict`：None 抛 RecordNotFoundError
- `delete_log(log_id)`：先 exists 校验
- `batch_delete_logs(log_ids)`：空列表抛 InvalidParameterError
- `clear_logs(days)`
- `get_statistics(days)`
- `prepare_export(**filters, start_time, end_time) -> str`：生成文件名（时间戳），返回文件名；目录创建惰性发生在写出时
- `write_export_csv(start_time, end_time, filters, export_path)`：后台任务执行体（列名映射 + csv.DictWriter + 失败 logging，逻辑自 `_export_logs_to_csv` 平移）
- `resolve_download_path(filename) -> Path`：路径穿越校验（..// \）+ 存在性校验，失败抛 InvalidParameterError/RecordNotFoundError；导出根目录常量 `EXPORT_DIR = ./exports/auditlogs` 移入 service

字段清单（AUDIT_LOG_LIST_FIELDS/DETAIL_FIELDS）随查询逻辑住 repository；CSV 列名映射住 service（展示语义）。

### D3 路由薄壳形态

每个端点：`@inject` + service 注入参数置于无默认值区；`BackgroundTasks` 保留路由参数（框架对象不入 service）；`FileResponse` 由路由根据 service 返回的 Path 构造。权限判断 `if not current_user.is_superuser: raise AuthorizationError(...)`——HTTPException(403) 改 AuthorizationError（语义等价、走统一异常处理器）。`from app.schemas.apis import *` 删除（无使用）。

### D4 模型瘦身

删除 `AuditLog.get_logs_statistics`/`batch_delete`/`get_logs_by_date_range`（死代码）与函数体；`to_dict` 保留（与其他模型一致的实例序列化）。调用方迁移：
- auditlog 路由 → service（本次）
- `core/overview.py:105` → `container.audit_log_repository().get_statistics(days=7)`（该函数已有延迟 import container，顺延用之；任务 3 整体迁移时自然带走）
- `test_overview.py:91` patch 目标 `app.core.overview.AuditLog.get_logs_statistics` → patch repository 实例方法（`patch.object(container.audit_log_repository(), "get_statistics")` 或等价模块级目标）

### D5 容器与 wire

`Container` 新增：
```python
audit_log_repository = providers.Singleton(AuditLogRepository)
audit_log_service = providers.Singleton(AuditLogService, audit_log_repository=audit_log_repository)
```
`application.py` 的 wire modules 列表加入 auditlog 路由模块。

### D6 测试策略

- 新增 `test_audit_log_service.py`：模块级 `audit_log_service = container.audit_log_service()`，`patch.object(audit_log_service.audit_log_repository, ...)` mock 数据访问；覆盖游标编解码往返、decode 失败、detail 未找到、batch 空列表、clear days 构造、导出文件名生成、下载路径穿越拒绝
- `test_overview.py` 适配 patch 目标
- 全量回归 85+ passed

## Risks / Trade-offs

- **行为漂移风险**：查询构造逐行平移不改逻辑；CSV 列映射逐字段核对；导出目录与文件名格式保持（前端下载名依赖）
- **cursor 协议兼容**：编解码算法原样平移（json.dumps separators、urlsafe_b64encode），存量前端游标继续可用
- **AuthorizationError 替代 HTTPException(403)**：均为 403 响应，异常处理器统一输出；契约不变

## Migration Plan

纯内部重构，无数据/接口迁移。部署即可用。

## Open Questions

无。
