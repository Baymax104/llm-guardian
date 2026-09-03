# Design: refactor-container-lifecycle

## Context

模块级 `container = Container()` 的消费面（探查确认）：
- 模块加载期取实例：`dependency.py:29-33`（5 实例）、`bootstrap.py:18-21`（5 实例）
- 模块级 import、运行期使用：`middlewares.py:74`（中间件 `__init__`）、`base/meta.py:18`、`application.py`（lifespan/create_app）、`cli.py:81,88`
- 测试 8 文件模块级取 service 实例

`dependency.py` 导出消费矩阵：`CurrentUser`（7 路由）、`RequirePermission`（`api/v1/__init__` 1 处）、`auth_control`（`base/auth.py` 4 处直调 + test_auth_security）、`permission_control`（仅测试）、3 repo 实例与 `get_page_params`（零消费）。

## Goals

- 三链路容器隔离：创建点在链路入口，非模块级共享
- `dependency.py` 零容器 import（环彻底消失）
- 删除全部死代码；`base` 域直调改注入
- 全部端点行为与契约不变

## Non-Goals

- 不启用 auto_wire=True；不做 request-scoped 容器；不改业务逻辑

## Decisions

### D1: 容器类纯净化 + 声明式 wiring 配置

```python
class Container(containers.DeclarativeContainer):
    wiring_config = containers.WiringConfiguration(
        modules=[
            "app.api.v1.apis", "app.api.v1.auditlog", "app.api.v1.roles",
            "app.api.v1.system_settings", "app.api.v1.upload", "app.api.v1.users",
            "app.api.v1.base.auth", "app.api.v1.base.meta", "app.api.v1.base.profile",
        ],
        auto_wire=False,
    )
    # ... providers 原样
# 文件底部不再有 container = Container()
```

- 模块路径用绝对路径（相对路径 `..` 前缀跨包支持未验证，绝对路径零歧义）。
- `auto_wire=False` 的理由：测试 8 文件各自实例化容器，若自动 wiring 则每次实例化都重复 patch 同一路由模块（wrapper 嵌套风险）；显式 wire 只在 server 链路发生一次。

### D2: dependency.py 重写为纯依赖出口（~25 行）

```python
async def get_current_user(request: Request) -> User:
    return await request.app.state.container.auth_control().is_authed(request)

async def require_permission(request: Request) -> None:
    await request.app.state.container.permission_control().has_permission(request)

CurrentUser = Annotated[User, Depends(get_current_user)]
RequirePermission = Depends(require_permission)
```

- 删除：3 repo 实例、`get_page_params`、`auth_control`/`permission_control` 模块级实例、AuthControl/PermissionControl re-export、`from app.core.container import container`。
- **路由零改动**：`CurrentUser`/`RequirePermission` 的 import 路径与用法不变。
- 存在性论证：7 个路由模块需要稳定的别名单一来源；并入 `core/auth.py` 会混淆领域类与 HTTP 装配——它是 HTTP 层与容器的适配层。

### D3: server 链路——create_app 内建容器 + app.state

```python
def create_app() -> FastAPI:
    container = Container()
    app = FastAPI(..., middleware=make_middlewares(), ...)
    app.state.container = container
    register_exceptions(app); register_routers(app, prefix="/api")
    container.wire()   # 唯一 wiring 点；此时路由模块已全部完整加载
    ...
```

- `lifespan(app)` 内经 `app.state.container` 取 `system_setting_service`。
- 时序安全：`container.wire()` 为运行期调用，容器实例已存在；wiring 按字符串 import 目标模块时，`from app.core.container import Container`（类）命中已完全初始化的模块——无环。
- asgi 入口（`app = create_app()`）与 cli serve（Granian 引用 asgi）自动获得该行为，无需改动。

### D4: base 域注入化

- `base/auth.py`：`access_token`/`refresh_token` 端点追加 `auth_control: Annotated[AuthControl, Depends(Provide[Container.auth_control])]` + `@inject`（wiring_config 已含 base.auth）；4 处 `auth_control.xxx` 直调改 `self` 参数引用。
- `base/meta.py`：`app_meta` 改 `@inject` + `Annotated[RuntimeConfig, Depends(Provide[Container.runtime_config])]`，返回 `runtime_config.application.model_dump()`；删除 `container` import。

### D5: 中间件 dispatch 期解析（make_middlewares 零参兼容）

```python
async def after_request(self, request, response, process_time):
    ...
    repository = request.app.state.container.audit_log_repository()
    await BgTasks.add_task(repository.create, data)
```

- 删除 `__init__` 的容器解析与 `from app.core.container import container`。
- `make_middlewares()` 签名不变 → `test_log_system.py:138` 零参调用兼容。
- dispatch 期 `request.app.state.container` 已在 create_app 设置 ✓；每请求经 Singleton 解析，开销可忽略。

### D6: bootstrap 参数化 + CLI 命令自建容器

- `core/bootstrap.py`：删除 5 个模块级实例与 `from app.core.container import container`；`init_superuser`/`seed_base_data`/`bootstrap_database`/`refresh_api_metadata`/`sync_default_role_permissions` 等被 cli 调用的公开函数签名追加 `container` 参数，函数体内 `container.xxx()`。
- `cli.py`：`bootstrap`/`db upgrade` 等命令入口局部 `container = Container()`，传参调用；`ensure_defaults` 调用改 `container.system_setting_service()`。serve 命令不经容器（Granian → asgi → create_app 自建）。

### D7: 测试链路自建容器

- 8 个测试文件：`from app.core.container import Container` + 模块级 `container = Container()`，原 `container.xxx()` 取实例代码不变。
- Singleton 一致性：patch 与被测代码同用文件级容器实例 → 语义保持。
- `test_auth_security.py`：`auth_control`/`permission_control` 改从自建容器解析（`container.auth_control()`），~15 处引用机械替换。
- `test_bootstrap.py`：`patch("app.core.bootstrap.user_repository.exists_any")` 等锚点失效 → 改 patch 自建容器解析的实例（`patch.object(container.user_repository(), "exists_any", ...)` 或传参 mock）；EnsureDefaults 用例改传自建容器。
- `test_multipart_uploads.py`：显式传 service 实例的 5 处保持（实例来自自建容器）。

### D8: 行为不变量

- 认证/权限判定逻辑、错误码与文案逐字不变（仅解析路径从模块级实例 → 请求期容器）。
- 119 单测基线；Apifox 5 回归用例（登录/app_meta/用户列表/审计列表/overview）全过。

## Risks / Trade-offs

- **每请求 `app.state` 解析开销**：属性访问 + Singleton 缓存调用，纳秒级，可忽略。
- **测试重写面**（test_auth_security/test_bootstrap）：机械替换为主，断言零变化。
- **wiring 时序**：wire() 在 create_app 运行期单点执行，早于任何请求；CLI/测试不 wire（不经 Provide）。

## Migration Plan

单批原子替换；无 DB/契约/前端影响。任务组 1-4 原子（容器类与全部消费点必须同批切换）。

## Open Questions

无。
