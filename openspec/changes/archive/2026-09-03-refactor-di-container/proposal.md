# 提案：refactor-di-container

## Why

后端当前依赖「类 + 模块级单例 + 直接 import」的 Service Locator 风格管理 repository 与 service，依赖关系硬编码在模块 import 中，无法替换、无法统一装配，测试只能通过 patch 模块命名空间下的单例属性来隔离依赖。引入 `dependency-injector` 容器并接入 FastAPI `Depends` 注入，可以把依赖组装收敛到一处、显式化构造注入，并为后续测试 override 与扩展（如换实现）铺路。同时项目中 controllers 层已基本废弃（仅剩 `upload_controller` 被 `upload_service` 纯转发引用），存在 `CRUDBase` 与 `BaseRepository` 两套重复 CRUD 基类，应顺手清理。

## What Changes

- 新增 `app/core/container.py`：`dependency-injector` 的 `DeclarativeContainer`，以 `Singleton` provider 管理 4 个 repository 与 7 个 service，service 通过构造注入持有依赖。
- 新增依赖 `dependency-injector>=4.45`（pyproject.toml + uv.lock）。
- 删除各 repository / service 模块底部的模块级单例行，删除 `app/repositories/__init__.py` 与 `app/services/__init__.py` 的单例 re-export。
- 路由层（6 个路由文件）改为 `Annotated[XxxService, Depends(Provide[Container.xxx])]` 端点参数注入，删除路由内的模块级 service import。
- `application.py` 的 `create_app()` 中显式 `container.wire(modules=[...路由模块...])`。
- 低优先级消费点（`app/core/dependency.py`、`app/core/bootstrap.py`、`application.py` lifespan）改为模块级从容器解析实例（一行 `container.xxx()`），类结构与行为不动。
- **清理死代码**：删除 `app/controllers/` 整个目录；`UploadController`（553 行）逻辑合并入 `UploadService`；删除 `app/core/crud.py`（`CRUDBase` 仅被死 controller 引用）。
- 测试适配：约 90 处 `patch("app.services.X.repo.method")` 字符串 patch 改为从容器取实例 + `patch.object(...)`，语义连续（Singleton 保证实例唯一）。
- **明确不改**：`AuthControl` / `PermissionControl` 类结构与热更新链、`DatabaseRuntime` / `app.state`、`CTX_BG_TASKS`、`settings` 全局单例（不引入 `Configuration` provider）、`auditlog.py` 直连 ORM 的路由、`ApiRepository` 的 staticmethod 类调用。

## Capabilities

### New Capabilities

- `di-container`: 依赖注入容器装配能力——容器统一创建并提供 repository 与 service 实例，service 间依赖通过构造注入表达，HTTP 端点通过 FastAPI `Depends` 获取 service，旧模块级单例出口全部移除，死代码 controllers 层与重复 CRUD 基类清理。

### Modified Capabilities

（无——`openspec/specs/` 当前为空，且本次为内部结构重构，不改变任何对外 API 行为。）

## Impact

- **代码**：
  - 新增：`app/core/container.py`
  - 删除：`app/controllers/`（5 文件）、`app/core/crud.py`
  - 重写：`app/services/upload_service.py`（合并 UploadController 逻辑）
  - 修改：`app/repositories/`（4 文件 + `__init__.py`）、`app/services/`（6 文件 + `__init__.py`）、`app/api/v1/`（6 个路由文件）、`app/application.py`、`app/core/dependency.py`、`app/core/bootstrap.py`、`pyproject.toml` / `uv.lock`
  - 测试：`app/tests/` 中 6 个测试文件的 patch 目标机械替换
- **依赖**：新增运行时依赖 `dependency-injector`（C 扩展，Windows/Linux 均有 wheel）
- **对外 API**：无变化——路由路径、请求/响应结构、鉴权行为全部保持
- **风险**：
  - Singleton 惰性实例化时机由「import 时」变为「首次解析时」（repository/service 构造均无副作用，安全）
  - `wire()` 必须在路由模块 import 之后调用，放早会导致 `Provide[...]` 不解析
  - `system_setting_service` 仍依赖 `AuthControl`（保留现状，不与容器成环）
