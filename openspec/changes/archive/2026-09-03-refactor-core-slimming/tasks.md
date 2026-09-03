# Tasks: refactor-core-slimming

> 实施注记：组 1-3 为原子批次（repository 新建、注入与消费点切换必须同批完成）；组 4-5 依赖组 1-3。
>
> 实施补充记录：
> - 实施中发现 `BaseRepository.create(obj_in)` 接收单个 dict/schema 而非 kwargs，中间件落库改为 `BgTasks.add_task(repository.create, data)`（dict 形态），语义与原 `AuditLog.create(**data)` 等价。
> - `extract_response_body(response)` 平移时删除了未使用的 `request` 参数（原 `get_response_body(request, response)` 中 request 从未被使用）。
> - 冒烟注意：Git Bash curl 发送中文 JSON body 会以 GBK 字节编码导致 500，属测试方法问题；用 ASCII 标题验证热更链路（openapi `info.title` 即时反映 ✓）。
> - 测试基线：113 passed（109 + 新增 test_rate_limit_repository.py 4 用例）。

## 1. RateLimit repository 与注入

- [x] 1.1 新建 `app/repositories/rate_limit_repository.py`：`clear_expired`/`get_or_create_bucket`/`increment_and_refresh`/`clear_all` 四原语（F 表达式与二次 get 语义逐行平移）
- [x] 1.2 `app/core/auth.py`：`__init__` 追加 `rate_limit_repository` 注入；`enforce_rate_limit` 及过期清理改走 repository；删 `RateLimitBucket`/`F` import
- [x] 1.3 `app/core/container.py`：注册 `rate_limit_repository` Singleton；`auth_control` 与 `system_setting_service` 接线
- [x] 1.4 `app/services/system_setting_service.py`：注入 `rate_limit_repository`；`update_security` 的 `RateLimitBucket.all().delete()` → `clear_all()`；删 model import

## 2. system_setting_service 解耦 FastAPI

- [x] 2.1 新建 `app/core/app_metadata.py`：`apply_runtime_app_metadata(app, application)`（title/description/openapi_schema）
- [x] 2.2 `system_setting_service.py`：删 `apply_app_metadata` 与 `fastapi` import；新增 `get_app_metadata()`；`update_application_settings` 删 `app` 参数
- [x] 2.3 `app/application.py` lifespan：改用 `apply_runtime_app_metadata(app, service.get_app_metadata())`
- [x] 2.4 `app/api/v1/system_settings/system_settings.py`：`update_application` 路由删 `app=` 传参，保存成功后调用 `apply_runtime_app_metadata(request.app, service.get_app_metadata())`

## 3. 审计中间件拆分（原子批次）

- [x] 3.1 新建 `app/core/audit_capture.py`：`SENSITIVE_KEYS`/`redact_sensitive_data`/`safe_serialize`/`collect_request_args`/`extract_response_body`/`lenient_json`/`build_request_log`/`should_skip` 纯函数平移
- [x] 3.2 `app/core/middlewares.py`：`HttpAuditLogMiddleware` 瘦身为配置+调度；落库 `AuditLog.create` → `audit_log_repository.create`（`__init__` 时经 container 解析）；删 `AuditLog` import
- [x] 3.3 批次验证：`uv run python -m pytest app/tests`（预期 middleware 测试与 RateLimitBucket patch 用例失败，进入组 4 适配）

## 4. navigation 迁移与测试适配

- [x] 4.1 `git mv app/core/navigation.py app/services/navigation.py`；`bootstrap.py`/`auth_service.py`/`role_admin_service.py` import 更新
- [x] 4.2 `test_auth_security.py` `AuditLogMiddlewareSecurityTestCase` 改调 `audit_capture` 函数（断言零变化）
- [x] 4.3 `test_system_settings.py`：`RateLimitBucket` patch → `patch.object(system_setting_service.rate_limit_repository, "clear_all", AsyncMock())`；`update_application` 相关断言适配
- [x] 4.4 新建 `test_rate_limit_repository.py`：四原语调用形态（mock ORM）
- [x] 4.5 全量 `uv run python -m pytest app/tests` 通过

## 5. 端到端验证

- [x] 5.1 serve 冒烟：登录 200（限流链路经 repository）；执行一次请求后审计日志落库正常（`list` 接口可见新记录）；更新 application 设置后 `/docs` 标题即时变化
- [x] 5.2 对照 spec 复核；rg 终验：`auth.py`/`system_setting_service.py`/`middlewares.py` 无 `RateLimitBucket|AuditLog` import、service 无 `from fastapi import`
