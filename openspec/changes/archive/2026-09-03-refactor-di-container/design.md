# 设计：refactor-di-container

## Context

当前后端依赖管理现状（探查结论）：

- **模块级单例**：每个 `app/repositories/*_repository.py` 与 `app/services/*_service.py` 底部实例化单例（如 `user_repository = UserRepository()`），经包 `__init__.py` re-export；服务内部直接 `from app.repositories import user_repository`，构造函数不接收依赖。
- **FastAPI `Depends` 仅用于 HTTP 边界**：`app/core/dependency.py` 的 `AuthControl` / `PermissionControl` / `CurrentUser` / `RequirePermission`，业务 service 不走 `Depends`。
- **遗留结构**：`app/controllers/` 仅 `upload_controller`（553 行，含真正的上传逻辑）被 `upload_service`（34 行纯转发壳）引用；`user.py` / `role.py` / `api.py` 三个 controller 零引用；`app/core/crud.py` 的 `CRUDBase` 只被这三个死 controller 使用，与 `BaseRepository` 重复。
- **测试写法**：约 90 处 `patch("app.services.X.y_repository.method")` 字符串 patch——本质是 patch 单例实例的属性。
- **非路由消费点**：`app/core/dependency.py`、`app/core/bootstrap.py`（CLI seed/sync 路径）、`app/application.py`（lifespan）直接 import 单例。

约束：不改变任何对外 API 行为；`AuthControl` / `PermissionControl` / `DatabaseRuntime` / `settings` 的重构不在本次范围。

## Goals / Non-Goals

**Goals:**

- repository 与 service 的创建统一收敛到 `dependency-injector` 容器，依赖关系显式表达为构造注入。
- 路由端点通过 FastAPI `Depends(Provide[...])` 获取 service。
- 删除全部模块级单例出口与死代码（controllers 层、`CRUDBase`）。
- 全部现有测试保持通过（patch 目标机械替换，语义连续）。

**Non-Goals:**

- 不引入 `providers.Configuration`，`settings` 全局单例保持现状。
- 不重构 `AuthControl` / `PermissionControl` 的类结构与热更新链（仅改 repository 实例的 import 来源）。
- 不容器化 `DatabaseRuntime` / `app.state` / 中间件 / `CTX_BG_TASKS`。
- 不改动 `auditlog.py` 路由（直连 ORM，无 service）与 `ApiRepository` 的 staticmethod 类调用（`catalog.py` / `application.py`）。

## Decisions

### D1. 容器位置与结构：`app/core/container.py`

```python
from dependency_injector import containers, providers

from app.repositories.api_repository import ApiRepository
# ... 其余 repo / service 类 import（只 import 子模块，不 import 包 __init__，避免环）

class Container(containers.DeclarativeContainer):
    user_repository = providers.Singleton(UserRepository)
    role_repository = providers.Singleton(RoleRepository)
    api_repository = providers.Singleton(ApiRepository)
    system_setting_repository = providers.Singleton(SystemSettingRepository)

    admin_permission_service = providers.Singleton(AdminPermissionService, role_repository=role_repository)
    auth_service = providers.Singleton(AuthService, user_repository=user_repository,
                                       role_repository=role_repository, api_repository=api_repository)
    api_admin_service = providers.Singleton(ApiAdminService, api_repository=api_repository)
    role_admin_service = providers.Singleton(RoleAdminService, role_repository=role_repository,
                                             api_repository=api_repository,
                                             admin_permission_service=admin_permission_service)
    user_admin_service = providers.Singleton(UserAdminService, user_repository=user_repository,
                                             role_repository=role_repository,
                                             admin_permission_service=admin_permission_service)
    system_setting_service = providers.Singleton(SystemSettingService,
                                                 system_setting_repository=system_setting_repository)
    upload_service = providers.Singleton(UploadService, system_setting_service=system_setting_service)

container = Container()
```

**备选**：容器放 `app/container.py` 顶级——被否，`app/core/` 已承载框架装配能力（`init_app.py`、`bootstrap.py`），放 core 更贴合现有组织。
**备选**：用 `WiringConfiguration(modules=[...])` 自动 wire——被否，会在容器文件中反向引用路由模块，引入 import 环风险；显式 `wire()` 更可控。

### D2. 路由注入姿势：`Annotated[Service, Depends(Provide[Container.x])]` + `@inject`

采用 dependency-injector 官方 FastAPI 集成姿势：

```python
from typing import Annotated
from fastapi import Depends
from dependency_injector.wiring import Provide, inject

from app.core.container import Container
from app.services.user_admin_service import UserAdminService

@router.get("/list", summary="查看用户列表")
@inject
async def list_user(
    service: Annotated[UserAdminService, Depends(Provide[Container.user_admin_service])],
    page: int = Query(1, description="页码"),
):
    ...
```

每个路由文件删除顶部 `from app.services import xxx_service`。

**实施补充（关键）**：端点必须叠加 `@inject` 装饰器（置于 `@router.xxx` 之下）。机制：装饰器自下而上执行，`@inject` 先将函数包装为 wiring patched wrapper，`@router` 注册的才是 wrapper；请求时 FastAPI 调用 `Provide[...]` marker 得到 marker 自身（`_Marker.__call__` 返回 self），wrapper 内的 `DependencyResolver` 检测到 kwargs 中的 marker 值并替换为容器解析实例。若缺少 `@inject`，router 持有原函数引用、`wire()` 的 setattr 无法替换，端点将收到 `'Provide' object has no attribute ...`（冒烟实测确认）。另：`Annotated[..., Depends(...)]` 参数无默认值，必须置于带默认值的 `Query`/`File`/`Cookie` 参数之前，否则 Python 语法错误。

**备选**：路由级 `APIRouter(dependencies=[Depends(Provide[...])])`——被否，无法按端点声明所需 service，且与现有 `RequirePermission` 路由级依赖语义混淆。

### D3. service 构造注入；跨 service 依赖也走构造注入

`AdminPermissionService(role_repository)` 等签名见 D1 表。`user_admin_service` 对 `auth_service` 模块的 `USER_RESPONSE_EXCLUDED_FIELDS` 是纯常量 import，保留不动（无环、无状态）。`system_setting_service` 对 `AuthControl` 的依赖保留 import（Non-Goal 范围）。

**备选**：service 方法签名用 `@inject` + `Provide[...]` 默认参数注入——被否，方法级注入散落各处，构造注入一次性表达依赖图，且与容器 Singleton 天然配合。

### D4. 单例出口全部删除；低优先级消费点一行取实例

`app/repositories/__init__.py` / `app/services/__init__.py` 不再 re-export 实例（改为空或仅导出类）。被断的 import 按下表机械修复：

| 消费点 | 修复方式 |
| --- | --- |
| `app/core/dependency.py` | `from app.core.container import container`；模块级 `user_repository = container.user_repository()` 等 3 行。类结构不动 |
| `app/core/bootstrap.py` | 同法取 `role_repository`、`user_repository`、`api_admin_service` |
| `app/application.py` lifespan | `system_setting_service = container.system_setting_service()` |

**备选**：保留 `__init__.py` 兼容出口（`xxx = container.xxx()`）——被否，会形成「container → 子模块 → 包 `__init__` → container」的部分初始化 import 环风险，且 Service Locator 残留违背改造目标。

**理由**：Singleton 的惰性解析保证这些模块级取值与原「import 时实例化」行为等价（构造无副作用），测试中 patch 这些名字的实例属性语义连续。

### D5. upload 合并：`UploadController` → `UploadService`

`app/controllers/upload.py` 的全部逻辑（含 `oss2` 条件 import、`OSS_AVAILABLE` 常量、图片转 WebP、OSS/本地存储操作）搬入 `app/services/upload_service.py`；`get_storage_settings()` 改为调用构造注入的 `self.system_setting_service.get_runtime_storage_settings()`；`UploadService.__init__(self, system_setting_service)`。随后删除 `app/controllers/` 整个目录。

`test_system_settings.py` 中 `app.controllers.upload.OSS_AVAILABLE` 的 patch 目标改为 `app.services.upload_service.OSS_AVAILABLE`；`upload_controller` 引用改为 `upload_service`。

### D6. wire 时机：`create_app()` 内、路由模块 import 之后

```python
# application.py
from app.core.container import container

def create_app() -> FastAPI:
    container.wire(modules=[
        app.api.v1.base.base, app.api.v1.users.users, app.api.v1.roles.roles,
        app.api.v1.apis.apis, app.api.v1.upload.upload, app.api.v1.system_settings.system_settings,
    ])
    ...
```

wire 必须晚于路由模块 import（`register_routers` 前后皆可，模块已加载即可）。

### D7. 测试适配：容器取实例 + `patch.object`

原 patch 字符串 `patch("app.services.X.y_repo.method")` 的语义是「取模块命名空间下 `y_repo` 指向的对象，替换其 `method` 属性」。改造后同一对象可从容器获得（Singleton 唯一实例），机械替换：

```python
# 之前
with patch("app.services.user_admin_service.user_repository.get", new=AsyncMock(...)):
# 之后
user_admin_service = container.user_admin_service()
with patch.object(user_admin_service.user_repository, "get", new=AsyncMock(...)):
```

路由模块 patch（`test_multipart_uploads.py` 的 `app.api.v1.base.base.auth_service.xxx`）同理改为 `patch.object(container.auth_service(), "xxx", ...)`。

**备选**：`container.xxx.override(providers.Singleton(MockClass))` 容器级 override——更「正统」但需为每个测试场景构造 mock 类，改动量与侵入性均高于 patch.object；本次不做，待后续测试体系演进时再评估。

## Risks / Trade-offs

- [Singleton 惰性实例化时机变化（import 时 → 首次解析时）] → repository / service 构造均无副作用（仅赋值模型类与依赖引用），风险可忽略；测试全量回归兜底。
- [wire 时机错误导致 `Provide[...]` 不解析（端点收到 Provider 对象）] → D6 明确 wire 位置；实施后用 `serve` 冒烟登录 + 一个带 service 注入的端点验证。
- [upload 合并搬运 553 行逻辑引入笔误] → 搬运以「剪切-粘贴 + 改 `self.system_setting_service` 调用」为限，不改逻辑；`test_multipart_uploads.py` 与 `test_system_settings.py` 回归覆盖上传主路径。
- [测试 patch 目标遗漏导致 AttributeError] → 按 6 个测试文件逐一机械替换后全量跑 `uv run python -m pytest app/tests`。
- [`dependency-injector` 为 C 扩展，需平台 wheel] → Windows / Linux 均有官方 wheel；`uv add dependency-injector` 后 CI / Docker 构建验证。
- [行为漂移风险（合并 upload、删兼容层）] → 分阶段提交（见 tasks），每阶段测试通过再进入下一阶段，可逐阶段回滚。

## Migration Plan

纯代码重构，无数据库迁移、无 `.env` 变更。按 tasks.md 的阶段顺序实施，每阶段独立可提交、可回滚。全部完成后验证：

1. `uv run python -m pytest app/tests`（全量）
2. `uv run python -m app bootstrap`（CLI 装配路径）
3. `uv run python -m app serve` 冒烟：登录 → `GET /api/v1/base/userinfo` → `GET /api/v1/user/list`（带 service 注入的端点）

回滚策略：git 按阶段提交，任一阶段异常直接 revert 该阶段提交。

## Open Questions

（无——测试适配策略、容器位置、wire 时机、死代码范围均已在探查与决策中定案。）
