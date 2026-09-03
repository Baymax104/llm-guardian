# Tasks: refactor-overview-service

> 实施注记：任务组 1-3 为原子批次（service 新建、调用方切换、旧文件删除同批完成）。

## 1. Repository 方法扩展

- [x] 1.1 `UserRepository` 加 `count_all()`/`count_active()`；`RoleRepository`/`ApiRepository` 各加 `count_all()`
- [x] 1.2 `AuditLogRepository` 加 `count_between(start, end)`/`list_recent(limit)`/`list_module_status_between(start, end)`

## 2. Service 新建（原子批次）

- [x] 2.1 新建 `app/services/overview_service.py`：`OverviewService(4 repo + runtime_config)`；get_platform_overview 编排（窗口计算/gather/图表聚合/recent 组装/system 元数据）；纯函数与常量自 core/overview.py 逐行平移
- [x] 2.2 `AuthService` 删 `get_platform_overview` 与 overview import；`base.py` `/overview` 端点注入改 OverviewService
- [x] 2.3 `container.py` 注册 overview_service Singleton；删除 `app/core/overview.py`
- [x] 2.4 批次验证：容器可导入、无 `app.core.overview` 残留引用（rg）

## 3. 测试与验证

- [x] 3.1 `test_overview.py` 适配：import 改 `app.services.overview_service`；模型 patch 全部改 `patch.object(overview_service.<repo>, ...)`；契约断言保持
- [x] 3.2 全量 `uv run python -m pytest app/tests` 通过
- [x] 3.3 serve 冒烟：`/api/v1/base/overview` 200 且响应结构与重构前一致（summary/system/audit_trend/charts/recent_activities 五块齐全）
