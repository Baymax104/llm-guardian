# Design: refactor-overview-service

## Context

`core/overview.py:get_platform_overview` 直连 ORM 聚合平台统计，经 `AuthService.get_platform_overview()` 转发供 base.py 调用。DI 容器已就绪，审计域 repository（任务 1）已存在。

## Goals

- 概览业务归位 service 层，经 repository 取数
- 消除 overview→container 延迟 import 防环 hack
- AuthService 回归纯认证职责

## Non-Goals

- 不改 `/overview` 响应结构（前端 Dashboard 依赖）
- 不做 base.py 域拆分（下一任务）
- 不引入统计缓存

## Decisions

### D1 OverviewService 依赖与形态

```python
class OverviewService:
    def __init__(self, user_repository, role_repository, api_repository,
                 audit_log_repository, runtime_config: RuntimeConfig): ...

    async def get_platform_overview(self) -> dict: ...
```

- app_title 读 `self.runtime_config.application.app_title`（构造注入，替代延迟 import container）
- 纯函数（_calculate_share/_resolve_status_bucket/_build_module_activity/_build_status_distribution）与 STATUS_DISTRIBUTION_LABELS 常量作为模块级私有随迁，逻辑逐行平移
- system 元数据块（migration_mode/seed_mode 等静态描述）原样保留

### D2 repository 最小方法集

新增方法均为薄查询（单行 return），不加业务：

| repository | 方法 |
|---|---|
| UserRepository | `count_all()`、`count_active()` |
| RoleRepository | `count_all()` |
| ApiRepository | `count_all()` |
| AuditLogRepository | `count_between(start, end)`（is_deleted=False）、`list_recent(limit)`（order_by -created_at）、`list_module_status_between(start, end)`（values("module", "status")） |

recent_logs 行组装（username/module/action 兜底链）属展示编排，留 service。

### D3 调用方切换

- `AuthService`：删 `get_platform_overview` 方法与 `from app.core.overview import ...` import
- `base.py`：`get_overview` 端点注入改 `Annotated[OverviewService, Depends(Provide[Container.overview_service])]`，函数名与路由路径不变
- `container.py`：`overview_service = providers.Singleton(OverviewService, user_repository=..., role_repository=..., api_repository=..., audit_log_repository=..., runtime_config=runtime_config)`
- 删除 `app/core/overview.py`

### D4 测试适配

`test_overview.py`：
- patch 目标从 `app.core.overview.User/Role/Api/AuditLog.*` 改为 `patch.object(overview_service.<repo>, "<method>")`（容器同一 Singleton 实例）
- 契约断言（system 块字段、charts 结构）保持不变
- 辅助函数（_build_module_activity/_build_status_distribution）import 路径改为 `app.services.overview_service`

## Risks / Trade-offs

- 行为漂移：查询逐行平移；7 日窗口/今日窗口边界计算原样（datetime.combine/time.min/timedelta）
- `recent_logs` 为模型实例列表（service 内组装后不再暴露模型）——响应字段名与兜底逻辑逐一核对

## Migration Plan

纯内部重构，无接口/数据迁移。

## Open Questions

无。
