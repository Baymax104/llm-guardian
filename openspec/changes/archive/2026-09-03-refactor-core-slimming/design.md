# Design: refactor-core-slimming

## Context

DI 容器、配置域分离、审计/overview/upload/base 五轮重构完成后，`app/core/` 剩余问题集中在：ORM 直连绕过 repository（auth 限流 3 处、system_setting_service 1 处、审计中间件落库 1 处）、`HttpAuditLogMiddleware` 五职责混杂、`system_setting_service` 持有 FastAPI 实例引用、navigation 业务数据错位。

关键消费方（保持不变）：
- `dependency.py` 模块级 `auth_control = container.auth_control()`；测试 patch `auth_control.enforce_rate_limit`（整体 mock，不触内部）
- `test_auth_security.py` 的 `AuditLogMiddlewareSecurityTestCase` 5 用例直调 middleware 方法（`redact_sensitive_data`/`get_request_args`/`get_request_log`/流式响应跳过）
- `test_system_settings.py` patch `app.services.system_setting_service.RateLimitBucket`
- `update_application` 路由的 `request` 参数（multipart 双模式判断）保留

## Goals

- core/ 与 service 层零 ORM 直连（限流桶、审计日志均走 repository）
- `HttpAuditLogMiddleware` 只做配置与调度
- `system_setting_service` 无 `fastapi` import
- navigation 归位 service 层

## Non-Goals

- 不重构限流算法（固定窗口分桶语义逐行保留）
- 不改审计日志字段协议与脱敏规则
- 不动 AccessLogMiddleware 与 app/api/catalog.py

## Decisions

### D1: RateLimitRepository 原语化，业务规则留在 AuthControl

新建 `app/repositories/rate_limit_repository.py`（裸继承 `BaseRepository`，模型 `RateLimitBucket`）：

- `clear_expired(current_time)` ← `RateLimitBucket.filter(expires_at__lt=...).delete()`
- `get_or_create_bucket(key, defaults)` ← `get_or_create`（返回 `(entry, created)`）
- `increment_and_refresh(bucket_id, count, expires_at)` ← `filter(id=..).update(count=F("count")+1, expires_at=..)` + `get(id=..)`
- `clear_all()` ← `all().delete()`

窗口计算、`max_requests` 判定、`RateLimitError` 抛出等业务规则保留在 `AuthControl.enforce_rate_limit`。`AuthControl.__init__` 追加 `rate_limit_repository` 注入；`system_setting_service.__init__` 同样注入（`update_security` 用 `clear_all()`）。container 注册 Singleton 并接线。

### D2: audit_capture.py 纯函数模块

自 `HttpAuditLogMiddleware` 平移（逻辑零变化）为模块级函数与常量：

- `SENSITIVE_KEYS`、`redact_sensitive_data(value)`、`safe_serialize(obj)`
- `collect_request_args(request)`（原 `get_request_args`）、`extract_response_body(response)`（原 `get_response_body`，`max_body_size` 提为模块常量）、`lenient_json(v)`
- `build_request_log(request, response)`（原 `get_request_log`：路由元数据匹配 + `ApiRepository.require_route_summary` 随迁调用）
- `should_skip(request, methods, exclude_paths_regex)`（原 `should_skip_log`）

`HttpAuditLogMiddleware` 保留：`__init__`（methods/exclude_paths/正则编译）、`before_request`/`after_request`/`dispatch` 调度（调用 capture 函数）。落库 `BgTasks.add_task(AuditLog.create, **data)` → `BgTasks.add_task(self.audit_log_repository.create, **data)`；中间件 `__init__` 时 `from app.core.container import container` 解析实例（middlewares→container→services→repositories 无环；中间件在 app 启动装配时实例化，container 模块早已加载完毕）。

### D3: app 元数据应用下沉到装配桥接模块

- `system_setting_service`：删 `apply_app_metadata` 与 `fastapi` import；新增 `get_app_metadata() -> ApplicationRuntimeSettings`（返回 `self.runtime_config.application`）；`update_application_settings` 删 `app` 关键字参数。
- 新建 `app/core/app_metadata.py`：`apply_runtime_app_metadata(app: FastAPI, application: ApplicationRuntimeSettings) -> None`（title/description/openapi_schema 三行赋值）。放独立模块而非 application.py 的原因：路由 import application.py 会与其顶部的 `from app.api import api_router` 构成加载环。
- `application.py` lifespan：`apply_runtime_app_metadata(app, service.get_app_metadata())`。
- `system_settings.py` `update_application` 路由：保存成功后 `apply_runtime_app_metadata(request.app, service.get_app_metadata())`（热更即时反映到 docs 行为保持）。

### D4: navigation 搬家零改动

`git mv app/core/navigation.py app/services/navigation.py`，内容零变化；消费方 `core/bootstrap.py`、`auth_service.py`、`role_admin_service.py` 三处 import 更新。理由：菜单树与菜单纯函数是被 service 层消费的业务领域知识，core/ 应只剩框架装配与基础设施。

### D5: 测试适配

- `test_auth_security.py` `AuditLogMiddlewareSecurityTestCase`：改 import `app.core.audit_capture` 的函数（`redact_sensitive_data(payload)`、`collect_request_args(request)`、`build_request_log(request, response)`），断言零变化；中间件实例构造断言（`make_middlewares` 注册数）不动。
- `test_system_settings.py`：`patch("app.services.system_setting_service.RateLimitBucket")` → `patch.object(system_setting_service.rate_limit_repository, "clear_all", new=AsyncMock())`；`update_application` 相关断言若涉 `apply_app_metadata` 改为验证 `get_app_metadata()` 返回值。
- 新增 `test_rate_limit_repository.py`：mock ORM 验证四原语的调用形态（filter/delete/get_or_create/F 自增）。

## Risks / Trade-offs

- **限流语义漂移风险**：`increment_and_refresh` 的 F 表达式与二次 get 语义逐行平移；repository 单测锚定调用形态。
- **中间件落库时机变化**：仅换可调用对象（`AuditLog.create` → `repository.create`），`BgTasks` 后台执行协议不变；冒烟验证审计日志正常写入。
- **trade-off**：middleware 持有 repository 实例而非 Depends 注入（中间件不在 DI 装饰链上），以 `__init__` 时 container 解析折中。

## Migration Plan

单批原子替换；无 DB/契约/前端影响。

## Open Questions

无。
