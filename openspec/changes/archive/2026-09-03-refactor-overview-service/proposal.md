# Proposal: refactor-overview-service

## Why

架构评审（P1-1）发现平台概览功能三处职责错位：

1. `core/overview.py` 是业务模块（平台统计）却住在框架装配层 core/，且直连 4 个 ORM 模型（User/Role/Api/AuditLog）绕过 repository
2. 函数体内延迟 import 容器获取 app_title（防环 hack，环链：container→auth_service→overview→container）
3. `AuthService.get_platform_overview()` 是纯转发壳——认证服务承担统计职责，唯一动机是 base.py 路由复用注入

## What Changes

1. 新建 `app/services/overview_service.py`：`OverviewService`——今日/7 日窗口计算、并行查询编排、图表聚合（模块活跃度/状态分布纯函数随迁）、system 元数据组装；依赖全部构造注入（4 个 repository + RuntimeConfig），消除延迟 import
2. 4 个 repository 各加最小计数/查询方法（user: count_all/count_active；role/api: count_all；audit_log: count_between/list_recent/list_module_status_between）
3. 删除 `core/overview.py`；`AuthService` 删 `get_platform_overview` 与相关 import
4. `base.py` 的 `/overview` 端点改注入 `OverviewService`（任务 2 拆 base 时随迁 dashboard 域）
5. 容器注册 `overview_service` Singleton；`test_overview.py` 适配（patch service 依赖的 repository）

### 不变的部分（Non-Goals）

- API 契约零变化（`/api/v1/base/overview` 路径与响应结构不变）
- 不拆 base.py（下一任务）
- chart 聚合算法逐行平移

## Impact

- 新增：overview_service.py（1）
- 删除：core/overview.py（1）
- 修改：auth_service.py（删转发）、base.py（端点注入）、container.py、user/role/api/audit_log 四个 repository（各 +1~2 方法）、test_overview.py
- 无迁移、无新依赖；风险低（纯重构 + 行为保持）
