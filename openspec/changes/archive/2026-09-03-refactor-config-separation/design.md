# 设计：配置职责分离（refactor-config-separation）

## Context

全局 `settings`（`app/settings/config.py`，pydantic-settings）承载 70 个字段的双重语义：34 个静态启动配置 + 31 个被 `SystemSettingService.apply_*_settings` 运行时覆写的热更字段（DB `system_setting` 表 4 个 key）+ 5 个仅运行时的 PrivateAttr（`LOGIN_PAGE_IMAGE_*`）。热更生效机制三种并存（AuthControl 快照+显式刷新 / 限流密码每请求直读 / 日志与元数据覆写+重建），并有三个灰色字段产生实际 bug 面（DEBUG 绕过生产校验、access_log 展示不一致）。前置探查已完成字段级归属矩阵与消费点全量盘点（见提案 Impact）。

前置依赖：`refactor-di-container` 已落地容器基础设施（`app/core/container.py`，Singleton + 构造注入 + wire），本变更直接复用。

## Goals / Non-Goals

**Goals:**

- `Settings` 回归纯静态启动配置（env 唯一来源，进程内只读）
- 热更配置唯一权威源 = DB `system_setting` 表；进程内经 `RuntimeConfig`（容器 Singleton）读取；env 不再参与任何热更配置
- bootstrap 幂等播种出厂默认（含 storage 组首次落库）
- 出厂默认单一来源 = `RuntimeConfig` 子模型 Field default
- 热更生效机制统一为「更新时原子替换子模型引用，消费点实时读引用」
- `AuthControl` 实例化并入容器，消除类属性快照与 `initialize()` 同步点

**Non-Goals:**

- 不改 `system_setting` 表结构与已有 DB 记录内容（无 schema 迁移）
- 不实现多 worker 配置广播（声明为已知限制）
- 不引入 `dependency-injector` 的 `Configuration`/`Resource` provider（RuntimeConfig 用普通 Singleton；探查已确认 Resource 语义不匹配）
- 不改 `DatabaseRuntime`/`app.state`/`CTX_BG_TASKS`/settings 全局单例的加载方式本身
- 不重构前端设置页组件结构（仅删 3 处 UI 与对应 payload 键）

## Decisions

### D1 RuntimeConfig 形态：4 个不可变 pydantic 子模型 + 聚合类，替换式更新

- 模型定义于 `app/schemas/runtime_config.py`：`ApplicationRuntimeSettings`(11 字段)、`LoggingRuntimeSettings`(3 字段)、`SecurityRuntimeSettings`(9 字段，`RATE_LIMIT_MAX_REQUESTS` 默认 1000)、`StorageRuntimeSettings`(10 字段) + 聚合类 `RuntimeConfig`（持有 4 个子模型引用）
- 子模型 immutable（`model_config = ConfigDict(frozen=True)`）；更新 = service 构造新子模型 → 整体替换聚合上的引用。asyncio 单线程下引用替换原子，消费点读到的永远是完整一致的某一代配置
- 备选「可变字段级赋值」被否：字段级可变使读取方可能看到半更新状态，且无法区分代际

### D2 出厂默认单一来源：子模型 Field default

- 种子（`ensure_defaults`）、读时合并（缺字段兜底）、CLI/启动早期日志配置，统一从 `XxxRuntimeSettings()` 默认构造取值
- 原 `build_default_*_payload` 从 settings 取值的逻辑全部改写，默认值污染链断裂
- `Settings` 删除项：23 个 Field（application 11 + logging 3 + security 9）+ 5 个 `LOGIN_PAGE_IMAGE_*` PrivateAttr + 6 个派生（5 个 property + `ip_whitelist` computed）。`logs_path` computed **保留**（`LOGS_ROOT` 已定稿静态化）

### D3 种子策略：幂等、key 级、按环境

- `SystemSettingService.ensure_defaults()`：对 4 个 key 逐一 `get_or_none`，仅缺失时 `set_value`（与 `core/bootstrap.py` 既有 `exists_any`/`get_or_create` 幂等风格一致）
- `APP_ENV=prod` 时 `LoggingRuntimeSettings` 种子采用生产值（retention=30、rotation="00:00"、max_file_size="50 MB"）；读路径不再隐式覆盖（`log_control.get_log_config` 的 prod override 删除）
- storage 组种子 = 出厂默认（provider=local 等），首次落库，管理界面即时可见
- 挂载点：`cli.py` 的 `bootstrap_application_data` 与 `seed_application_data` 均新增该步骤（bootstrap 与 `db seed` 两个入口都覆盖）

### D4 灰色字段定稿（四项已拍板）

| 字段 | 归属 | 动作 |
|------|------|------|
| `DEBUG` | 静态（留 env/Settings） | 从 `application_config` payload 与 `ApplicationSettingsDetail` 删除；日志级别恒由静态 `DEBUG` 决定 |
| `LOG_ENABLE_ACCESS_LOG` | 静态（留 Settings） | 从 `logging_config` payload 与 schema 删除（含 `access_log_requires_restart` 提示字段）；middleware 装配与 overview 展示从此一致 |
| `LOGS_ROOT` | 静态（留 env/Settings） | 从 `logging_config` payload 与 schema 删除；目录恒由 `settings.logs_path` 决定（热更目录的三风险：孤儿日志/采集失明/`logger.remove()` 后 mkdir 失败导致日志静默丢失） |
| `TRUST_PROXY_*`×2 | 静态（留 env/Settings） | 不进 payload，AuthControl 改读静态值 |

### D5 写路径：先 DB 后内存

`update_*` 流程：schema 校验 → `set_value`（DB）→ 构造新子模型替换 `RuntimeConfig` 引用 → 触发 refresh 钩子。DB 写失败时内存不动（一致性）；内存替换不会失败（纯赋值）。`apply_*_settings` 全部删除。

### D6 refresh 钩子：app 元数据与日志重建

- `app.title`/`app.description` 热更保留：`refresh_runtime_state(app=app)` 继续接收 app 引用（`apply_app_metadata` 逻辑保留，数据源改 RuntimeConfig）——这是 service 层传递 `app` 参数的唯一残存理由，接受
- 日志：`log_manager.setup_logger(force=True)` 在 logging 组更新后调用；`setup_logger` 改为参数化 `setup_logger(logging_cfg: LoggingRuntimeSettings, *, force=False)`，目录取 `settings.logs_path`。**保留模块级 `log_manager` 单例与其 patch 点**（`app.services.system_setting_service.log_manager.setup_logger` 字符串 patch 在测试中继续有效）
- 启动早期（lifespan 加载前）：`init_logging()` 用 `LoggingRuntimeSettings()` 出厂默认；lifespan 加载 DB 后若与默认不同再 force 重建（与现状行为等价）

### D7 AuthControl 实例化并入容器

- `AuthControl(runtime_config)` 构造注入；classmethod 全部转实例方法；`PermissionControl` 同样实例化（注入 `role_repository`/`api_repository`/`AuthControl` 实例）
- 读取统一：白名单/限流 = `self.runtime_config.security.*`（引用读取，热更即时生效）；代理配置 = `settings.TRUST_PROXY_*`（静态）
- 快照属性（`_ip_whitelist` 等）与 `initialize()` 删除；**安全配置更新时清空限流桶的语义保留**——`update_security_settings` 末尾直接 `RateLimitBucket.all().delete()`
- `CurrentUser = Annotated[User, Depends(auth_control.is_authed)]`：模块级 `auth_control = container.auth_control()` 后绑定实例方法；`RequirePermission` 同理；`dependency.py` 的模块级 repo 名字保留（测试 patch 目标）
- `system_setting_service` 对 `AuthControl` 的延迟 import 防环 hack 随之类消失（该 service 不再需要触碰 AuthControl）
- 容器注册：`auth_control = providers.Singleton(AuthControl, runtime_config=runtime_config)`；`runtime_config = providers.Singleton(RuntimeConfig)`（lifespan 加载后填充，见 D8）

### D8 加载时序与失败策略

```
CLI（bootstrap/db 命令）: init_logging(出厂默认) → 操作（不加载 RuntimeConfig）
serve:  init_logging(出厂默认) → create_app
        → lifespan: DB 可用后 load_runtime_config()（4 key 读时 merge 出厂默认）
          → 若 logging 组 ≠ 出厂默认 → setup_logger(force=True)
          → apply_app_metadata(app)
        → 请求期全部读 RuntimeConfig 引用
```

- 加载失败 = 启动失败（fail fast；bootstrap 已保证记录存在，merge 兜底新字段）
- `db upgrade` 场景（表可能未建）不触碰 RuntimeConfig（保持现状：仅 lifespan 加载）

### D9 演进兼容：读时 merge + 种子补缺

- 读路径保留 `{**出厂默认, **DB payload}` 合并（JSON 记录无 tombstone，无法区分「用户删除」与「新字段缺失」）
- bootstrap 对缺失 key 补种（key 级，不触碰已有 key 的任何字段）——新部署管理界面即时完整
- 新版本加字段：旧记录读时取默认 → 管理端保存后落库

### D10 多 worker 已知限制（声明，不解决）

Linux `workers=8` 下每 worker 独立 lifespan → 独立 RuntimeConfig 副本，热更仅对处理该请求的 worker 生效。现状（覆写 settings 单例）行为相同，非回归；SQLite 部署 `workers=1` 无碍。

### D11 前端与 API 契约

- `web/src/pages/SystemSettings/index.jsx`：删 `debug` 开关（application 页）、`logs_root` 输入与校验（logging 页，约 10 处引用）、`log_enable_access_log` toggle（含 requires_restart 提示文案，约 5 处）；payload 构造与回填同步删键
- 其余响应字段（键名与语义）保持不变；`app_meta` 响应结构不变（数据源改 RuntimeConfig）

## Risks / Trade-offs

- [测试改动面大：`test_system_settings.py` 的断言对象是「settings 被覆写」这一行为本身] → 断言迁移到 RuntimeConfig 引用；save/restore 样板（109-205 行）整体删除改为断言新引用；分批迁移并在批次末全量回归
- [`app_meta` 是前端首屏依赖] → 响应字段逐一保持（数据源切换不泄入 schema 变化）；冒烟覆盖登录页渲染
- [升级部署若 DB 无记录，原 env 配置的热更值失效（如 `RATE_LIMIT_MAX_REQUESTS=1000`）] → 已将出厂默认对齐 1000 消除主要差异；migration note 给出缓解路径（升级前在设置页保存一次落库）
- [`AuthControl` 测试的类级 patch（`patch.object(AuthControl, "_trust_proxy_headers", ...)`）随实例化失效] → 改 patch 实例属性/静态 settings；`test_auth_security.py` 全量迁移
- [多 worker 热更不同步] → 文档声明为已知限制（非回归）
- [回滚兼容：旧代码读到新 payload（缺 debug/logs_root 等键）] → 旧代码的 `build_default_*` merge 兜底这些键，回滚安全；DB 多出的 `storage_config` 记录旧代码同样直读兼容

## Migration Plan

1. 合并代码 → 运行 `uv run python -m app bootstrap`（应用迁移 + 播种 4 个 config key，已有 key 不覆盖）
2. 已有记录的部署无缝（读时 merge）；无记录的部署首次获得种子
3. 验证：管理端改白名单/密码策略即时生效；删除 `system_setting` 行后重跑 bootstrap 回到种子值
4. 回滚：还原代码即可（DB 记录向后兼容旧代码）

## Open Questions

（无——四项灰色字段决策已定稿：`RATE_LIMIT_MAX_REQUESTS=1000`、删 `debug` 字段、生产日志覆盖移入种子、`LOGS_ROOT` 静态化）
