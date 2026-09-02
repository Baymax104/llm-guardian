# 提案：配置职责分离（refactor-config-separation）

## Why

当前 `app/settings/config.py` 的全局 `settings` 单例同时承载「启动静态配置」与「运行时可变配置」两种职责：31 个字段被 `SystemSettingService` 在运行时直接覆写、5 个字段甚至是仅运行时存在的 PrivateAttr，且热更新生效机制不统一（快照刷新 / 每请求直读 / 覆写重建三种模式并存），导致默认值污染、启动前后行为不一致窗口、以及 DEBUG 绕过生产校验、access_log 展示与行为不一致等实际 bug 面。

## What Changes

- 新增 `RuntimeConfig`（容器 Singleton）：运行时配置的唯一进程内权威源，含 application(11) / logging(3) / security(9) / storage(10) 共 33 个字段；出厂默认值定义于其 pydantic 模型（单一来源）
- bootstrap 新增幂等播种步骤 `seed_system_settings()`：对 4 个 config key 仅在缺失时写入出厂默认（生产环境按 `APP_ENV` 采用生产值种子日志参数）；`db seed` 子命令同步包含
- **BREAKING** `Settings` 移出 23 个热更 Field、5 个 `LOGIN_PAGE_IMAGE_*` PrivateAttr 与 6 个派生 property/computed（`logs_path` 因 `LOGS_ROOT` 静态化而保留），回归纯静态启动配置；env 不再是任何热更配置的来源
- 灰色字段定稿：`DEBUG`、`LOG_ENABLE_ACCESS_LOG`、`LOGS_ROOT`、`TRUST_PROXY_*` 全部静态化（留 env / Settings），并从对应 DB payload 中移除；`RATE_LIMIT_MAX_REQUESTS` 出厂默认调整为 1000
- 删除 `SystemSettingService` 全部 `apply_*_settings` 对 settings 的覆写；`update_*` 改为「DB 持久化 + 刷新 RuntimeConfig 内存」原子写
- `AuthControl` 实例化并入容器（构造注入 RuntimeConfig），白名单/限流读取统一，类属性快照与 `initialize()` 同步点删除
- 消费点切换：`password.py`、`app_meta`/`overview` 端点、`log_manager.setup_logger` 参数化、`UploadService` storage 收编（消除每次上传查库）
- **BREAKING** API schema 变更：`ApplicationSettingsDetail.debug`、`LoggingSettingsDetail.logs_root` / `log_enable_access_log` / `access_log_requires_restart` 字段删除
- **BREAKING** `.env` 热更配置失效：升级部署若 DB 无记录，原 env 值不再生效，回落至出厂默认播种（migration note 说明缓解路径）
- 前端 SystemSettings 页移除 `debug` 开关、`logs_root` 输入、`log_enable_access_log` 开关
- `.env.example` 删除 12 行热更配置与 8 行死配置（`REDIS_*`×6、`PERMISSION_CACHE_TTL`、`PERMISSION_CONFLICT_CHECK`），`config.py` 删除 `REDIS_*` 字段
- 已知限制（非回归，声明）：Linux 多 worker 下 RuntimeConfig 为进程内副本，热更仅对处理请求的 worker 生效（现状覆写 settings 同样如此）

## Capabilities

### New Capabilities

- `runtime-config`: 运行时配置管理——bootstrap 幂等播种出厂默认、lifespan 从 DB 加载至进程内 `RuntimeConfig`、管理端更新原子写（DB + 内存）、静态/热更配置边界（字段归属矩阵）、全部消费点经注入读取

### Modified Capabilities

（无——`openspec/specs/` 尚无正式 spec；`refactor-di-container` 未 archive，`AuthControl` 容器化要求并入 `runtime-config` 能力）

## Impact

- **后端核心**：`app/settings/config.py`（删 23 字段+3 派生+REDIS 组）、`app/services/system_setting_service.py`（重构最大）、`app/core/container.py`（+RuntimeConfig、+AuthControl）、`app/core/dependency.py`（AuthControl 实例化）、`app/core/bootstrap.py` + `app/cli.py`（播种步骤）、`app/application.py`（lifespan 加载）、`app/utils/password.py`、`app/utils/log_control.py`（参数化）、`app/api/v1/base/base.py`（app_meta）、`app/core/overview.py`、`app/services/upload_service.py`
- **schema**：`app/schemas/system_settings.py`（删 4 字段）+ 新增 RuntimeConfig 模型
- **前端**：`web/src/pages/SystemSettings/index.jsx`（删 3 处 UI）、`web/src/api/`（如涉及）
- **配置**：`.env.example`（删 20 行）
- **测试**：`test_system_settings.py`（断言对象迁移，最大改动面）、`test_auth_security.py`、`test_bootstrap.py`（+种子断言）、`test_settings.py`、`test_multipart_uploads.py`
- **无数据库 schema 迁移**（`system_setting` 表不动）；无新依赖
