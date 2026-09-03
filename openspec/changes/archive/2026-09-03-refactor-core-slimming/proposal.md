# Proposal: refactor-core-slimming

## Why

架构评审 P2/P3 遗留项：`app/core/` 中仍存在跨层依赖与职责混杂——

1. **ORM 直连散布**：`core/auth.py` 的限流逻辑直连 `RateLimitBucket`（3 处），`system_setting_service` 直连 `RateLimitBucket.all().delete()`，`HttpAuditLogMiddleware` 落库直连 `AuditLog.create`——均绕过 repository 层，与已建立的分层约定（任务 1 建立）不一致。
2. **`HttpAuditLogMiddleware` 369 行五职责**：脱敏、请求采集、响应采集、审计数据组装、调度落库混在一个类中。
3. **`system_setting_service` 反向依赖 HTTP 层**：`import FastAPI` 并持有 `apply_app_metadata(app)`——配置 service 不应知道应用实例。
4. **`core/navigation.py` 业务领域数据错位**：菜单树与菜单纯函数是被 service/bootstrap 消费的业务知识，不属于框架装配层。

## What Changes

1. 新建 `app/repositories/rate_limit_repository.py`：限流桶数据访问原语（`clear_expired`/`get_or_create_bucket`/`increment_and_refresh`/`clear_all`），`auth.py` 与 `system_setting_service` 的 4 处 ORM 直连收编。
2. 新建 `app/core/audit_capture.py`：审计采集纯逻辑（脱敏/序列化/请求参数采集/响应体采集/审计数据组装）自中间件抽出；`HttpAuditLogMiddleware` 瘦身为配置+调度，落库改走 `audit_log_repository`。
3. `system_setting_service` 解耦：`apply_app_metadata(app)` 删除，改为 `get_app_metadata()` 返回数据；新建 `app/core/app_metadata.py` 的 `apply_runtime_app_metadata(app, application)` 由 `application.py`（lifespan）与 `system_settings.py`（更新路由）调用。
4. `navigation.py` 迁移 `app/core/` → `app/services/`（3 个消费方 import 调整，内容零变化）。

### Non-Goals

- 不拆分 `AccessLogMiddleware`（属 `log_control` 域，无突出问题）。
- 不动 `app/api/catalog.py`（仅被装配域 bootstrap/apis.py 消费，无反向依赖问题）。
- 不改变任何 HTTP 行为、审计日志字段、限流算法。

## Impact

- **修改**：`app/core/{auth,middlewares,container,bootstrap}.py`、`app/services/system_setting_service.py`、`app/application.py`、`app/api/v1/system_settings/system_settings.py`、`auth_service.py`/`role_admin_service.py`（navigation import）、测试 2 文件
- **新增**：`rate_limit_repository.py`、`audit_capture.py`、`app_metadata.py`、`app/services/navigation.py`（迁移）
- **风险**：限流桶语义迁移（原子自增 F 表达式）与审计中间件行为回归——单测锚定 + serve 冒烟（登录限流链路、审计日志落库）
