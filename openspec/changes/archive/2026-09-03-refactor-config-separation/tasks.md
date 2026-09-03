# Tasks: refactor-config-separation

> 实施注记：任务组 1-3 为原子批次（`Settings` 删字段与 `SystemSettingService` 改造必须同批完成，否则中间态不可运行）；任务组 5-6 依赖组 1 与组 3 完成。批次末统一运行测试验证。
>
> 实施决策与偏差记录：
> - `StorageRuntimeSettings` 实际 9 字段（任务 1.1 中「10 字段」为笔误，与 `build_default_storage_payload` 的 9 键对齐）；`local_url_prefix` 为派生键，不落库不进模型，由 `get_runtime_storage_settings()` 输出时补齐以维持下游 10 键契约。
> - `AuthControl`/`PermissionControl` 类定义移至新文件 `app/core/auth.py`（`dependency.py` 改薄壳 re-export），打破 container→dependency→container import 环；`AuthControl.__init__` 额外注入 `user_repository`；`PermissionControl.has_permission` 改为单 `request` 参数（内部直调 `self.auth_control.is_authed`）。
> - 顺带修复两个生产 bug：① `auth.py` `is_authed` 凭证分支对「未解析的 Security 默认值」必 401（影响全部 RequirePermission 路由直接调用链）；② `upload_service.get_storage_settings` 漏 `await` 导致上传 500。

## 1. RuntimeConfig 模型与容器注册

- [x] 1.1 新建 `app/schemas/runtime_config.py`：`ApplicationRuntimeSettings`(11 字段)、`LoggingRuntimeSettings`(3 字段)、`SecurityRuntimeSettings`(9 字段，`RATE_LIMIT_MAX_REQUESTS` 默认 1000)、`StorageRuntimeSettings`(10 字段，对齐现 `build_default_storage_payload`)，均 frozen pydantic 模型；聚合类 `RuntimeConfig`（持有 4 个子模型引用，初始为出厂默认实例）
- [x] 1.2 `app/core/container.py` 注册 `runtime_config = providers.Singleton(RuntimeConfig)` 与 `auth_control`（预留，组 5 实现）；验证 `container.runtime_config()` Singleton 唯一

## 2. Settings 清理与 .env 契约

- [x] 2.1 `app/settings/config.py`：删除 23 个热更 Field（application 11 + logging 3 + security 9）、5 个 `LOGIN_PAGE_IMAGE_*` PrivateAttr 与 property、`ip_whitelist` computed、`REDIS_*` 7 字段；保留 `LOGS_ROOT`/`logs_path`、`DEBUG`、`LOG_ENABLE_ACCESS_LOG`、`TRUST_PROXY_*`；清理 `print_startup_info` 引用
- [x] 2.2 `.env.example`：删除 `APP_TITLE`/`PROJECT_NAME`/`APP_DESCRIPTION`/`IP_WHITELIST`/`RATE_LIMIT_*`×3/`PASSWORD_*`×5 与死配置 `REDIS_*`×6/`PERMISSION_CACHE_TTL`/`PERMISSION_CONFLICT_CHECK`；加注「运行配置由管理端系统设置页管理，首次 bootstrap 自动播种」

## 3. SystemSettingService 改造（原子批次核心）

- [x] 3.1 删除全部 `apply_application_settings`/`apply_logging_settings`/`apply_security_settings` 及 `update_*`/`initialize_runtime_settings` 中对 settings 的覆写调用
- [x] 3.2 `build_default_*_payload`×4 改为从对应 `XxxRuntimeSettings()` 默认构造取值；`build_*_detail` 读时合并逻辑保留（数据源换新默认）
- [x] 3.3 新增 `load_runtime_config()`：从 DB 读 4 key（读时合并）→ 构造子模型替换 `self.runtime_config` 引用 → 返回是否与出厂默认不同（供日志重建判断）
- [x] 3.4 新增 `ensure_defaults()`：4 key 幂等播种（`APP_ENV=prod` 时日志组用生产值种子）
- [x] 3.5 `update_*`×4 重构为原子写：schema 校验 → `set_value` → 替换对应子模型引用 → refresh 钩子（logging 组 force 重建 logger；security 组清空 `RateLimitBucket`；application 组 `apply_app_metadata(app)`）
- [x] 3.6 构造函数注入 `RuntimeConfig` 聚合实例（与容器同一 Singleton）；容器 `system_setting_service` provider 补 `runtime_config=runtime_config`

## 4. bootstrap 与 CLI 挂载

- [x] 4.1 `app/cli.py`：`bootstrap_application_data` 与 `seed_application_data` 增加 `await container.system_setting_service().ensure_defaults()` 步骤（置于 seed_base_data 之后）
- [x] 4.2 `app/application.py` lifespan：`initialize_runtime_settings(app=app)` 替换为 `load_runtime_config` 流程（加载 → 日志组与默认不同则 `setup_logger(force=True)` → `apply_app_metadata(app)`）；启动早期 `init_logging` 改用出厂默认 + `settings.logs_path`

## 5. AuthControl / PermissionControl 实例化

- [x] 5.1 `app/core/dependency.py`：`AuthControl` 改实例类，`__init__(self, runtime_config: RuntimeConfig)`；白名单/限流读 `self.runtime_config.security`，代理读静态 `settings`；删类属性快照与 `initialize()`；模块级 `auth_control = container.auth_control()`，`CurrentUser`/`RequirePermission` 改绑实例方法；模块级 repo 名字保留（patch 目标）
- [x] 5.2 `PermissionControl` 同步实例化（注入 role/api repository），`RequirePermission` 装配点（`app/api/v1/__init__.py`）与 auditlog.py 6 处 `Depends(AuthControl.is_authed)`、base.py 4 处类方法调用点全部切换
- [x] 5.3 容器：`auth_control = providers.Singleton(AuthControl, runtime_config=runtime_config)`、`permission_control` 同理；`system_setting_service` 中 `AuthControl` 延迟 import 彻底删除（环已消失）

## 6. 消费点切换

- [x] 6.1 `app/utils/password.py`（17 处）：改读注入/全局 RuntimeConfig 的 `security` 组（函数签名或模块级取容器实例，保持可测试性）
- [x] 6.2 `app/api/v1/base/base.py` `app_meta` 端点与 `app/core/overview.py`：改读 `RuntimeConfig.application`（响应字段集不变）
- [x] 6.3 `app/utils/log_control.py`：`get_log_config`/`setup_logger` 参数化（接收 `LoggingRuntimeSettings`，目录取 `settings.logs_path`，删除 prod 隐式覆盖与 `DEBUG` 依赖改为静态 `settings.DEBUG`）；保留 `log_manager` 模块单例与 patch 点
- [x] 6.4 `app/services/upload_service.py`：`get_storage_settings` 改读 `self.system_setting_service.runtime_config.storage`（删每次上传查库）；`update_storage_settings` 补刷新 storage 子模型引用

## 7. API schema 契约收紧

- [x] 7.1 `app/schemas/system_settings.py`：`ApplicationSettingsUpdate/Detail` 删 `debug`；`LoggingSettingsUpdate/Detail` 删 `logs_root`/`log_enable_access_log`/`access_log_requires_restart`；校验器同步清理

## 8. 前端清理

- [x] 8.1 `web/src/pages/SystemSettings/index.jsx`：删 application 页 `debug` 开关、logging 页 `logs_root` 输入与校验（含 line 64/139/272/437/447/608/625/901-904）、`log_enable_access_log` toggle 与 requires_restart 文案；payload 构造/回填同步删键
- [x] 8.2 `cd web && pnpm lint && pnpm build` 通过

## 9. 测试适配

- [x] 9.1 `app/tests/test_system_settings.py`：断言对象从「settings 被覆写」迁移到「RuntimeConfig 引用更新」；save/restore 样板（109-205 行）删除；`initialize` 相关 mock 改为新流程
- [x] 9.2 `app/tests/test_auth_security.py`：类级 patch（`_trust_proxy_headers` 等）迁移为实例属性/静态 settings patch；`AuthControl.initialize` 用例改为配置更新链路验证
- [x] 9.3 `app/tests/test_bootstrap.py`：新增 `ensure_defaults` 播种断言（幂等：已有 key 不覆盖）
- [x] 9.4 `app/tests/test_settings.py`：删除已移除字段的用例（`ip_whitelist` env 读取等）；`app/tests/test_multipart_uploads.py`：storage mock 路径随内存化调整
- [x] 9.5 全量 `uv run python -m pytest app/tests` 通过

## 10. 端到端验证

- [x] 10.1 `uv run python -m app bootstrap`：全新库播种 4 key；重复执行不覆盖已修改值
- [x] 10.2 serve 冒烟：登录 → `app_meta`（无 debug/logs_root 回归）→ 管理端改密码策略 → 创建用户被拒 → 改白名单后访问控制变化 → 上传文件（storage 内存路径）→ 日志组修改后 force 重建
- [x] 10.3 对照 `specs/runtime-config/spec.md` 逐条复核；rg 终验：`apply_.*_settings`、`settings\.(APP_TITLE|IP_WHITELIST|RATE_LIMIT_|PASSWORD_|LOG_RETENTION)` 零残留（schema/default 定义处除外）
