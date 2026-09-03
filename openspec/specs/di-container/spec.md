# di-container Specification

## Purpose
TBD - created by archiving change refactor-di-container. Update Purpose after archive.
## Requirements
### Requirement: 容器统一装配 repository 与 service

系统 SHALL 提供一个 `dependency-injector` `DeclarativeContainer`（位于 `app/core/container.py`），以 `Singleton` provider 管理 4 个 repository（user / role / api / system_setting）与 7 个 service（auth / api_admin / role_admin / user_admin / admin_permission / system_setting / upload），且 service 对 repository 及 service 之间的依赖 MUST 通过构造函数注入表达，不得在模块内直接 import 依赖实例。

#### Scenario: 容器解析的实例全局唯一

- **WHEN** 任意时刻从容器两次解析同一 provider（如 `container.user_admin_service()`）
- **THEN** 两次返回同一对象实例（Singleton 语义）

#### Scenario: service 依赖经构造注入持有

- **WHEN** 容器解析 `user_admin_service`
- **THEN** 该实例持有的 `user_repository`、`role_repository`、`admin_permission_service` 与容器对应 provider 解析出的实例分别为同一对象

### Requirement: HTTP 端点通过 FastAPI Depends 注入 service

全部使用 service 的路由端点（`base`、`users`、`roles`、`apis`、`upload`、`system_settings` 共 6 个路由模块）SHALL 通过 `Annotated[XxxService, Depends(Provide[Container.xxx])]` 参数获取 service 实例，路由模块内 MUST NOT 保留模块级 service 单例 import。`create_app()` MUST 在路由模块 import 完成后调用 `container.wire(...)`。

#### Scenario: 端点正常解析 service

- **WHEN** 应用启动后请求任一携带 service 注入的端点（如 `GET /api/v1/user/list`，已通过 `RequirePermission` 鉴权）
- **THEN** FastAPI 从容器解析 service 实例并完成请求，端点收到的参数为 service 实例本身而非 Provider 对象

#### Scenario: 路由模块无模块级 service 出口

- **WHEN** 检查 `app/api/v1/` 下 6 个路由文件源码
- **THEN** 不存在 `from app.services import xxx_service` 或 `from app.services.xxx_service import xxx_service` 形式的模块级单例 import

### Requirement: 移除模块级单例出口

各 repository 与 service 模块 MUST NOT 在模块底部实例化并导出单例；`app/repositories/__init__.py` 与 `app/services/__init__.py` MUST NOT re-export 实例。依赖实例的唯一来源 SHALL 为容器。

#### Scenario: 单例出口清零

- **WHEN** 检索 `app/repositories/` 与 `app/services/` 全部模块
- **THEN** 不存在形如 `xxx_repository = XxxRepository()` 或 `xxx_service = XxxService()` 的模块级实例化语句

### Requirement: 非路由消费点从容器解析实例

`app/core/dependency.py`（AuthControl / PermissionControl）、`app/core/bootstrap.py`（CLI seed / sync）、`app/application.py`（lifespan）SHALL 通过模块级 `container.xxx()` 从容器解析所需实例；这些文件的类结构与既有行为 MUST 保持不变。

#### Scenario: AuthControl 鉴权行为不变

- **WHEN** 请求携带有效 Bearer token 访问受保护端点
- **THEN** `AuthControl.is_authed` 使用容器解析的 `user_repository` 完成用户校验，鉴权结果与改造前一致

#### Scenario: CLI bootstrap 路径正常

- **WHEN** 执行 `uv run python -m app bootstrap`
- **THEN** seed 与 API 元数据同步流程使用容器解析的实例正常完成，无 ImportError

### Requirement: 上传逻辑并入 UploadService 并移除 controllers 层

`UploadController` 的全部逻辑（含 `oss2` 条件 import、`OSS_AVAILABLE` 常量、图片转 WebP、对象存储与本地存储操作）SHALL 迁移至 `app/services/upload_service.py`，其存储配置读取 MUST 改为通过构造注入的 `system_setting_service`；`app/controllers/` 目录 SHALL 整体删除，上传对外行为 MUST 不变。

#### Scenario: 头像上传行为不变

- **WHEN** 登录用户调用 `POST /api/v1/base/upload_avatar` 上传有效图片
- **THEN** 返回与改造前一致的成功响应（URL 等字段结构不变）

#### Scenario: controllers 目录不存在

- **WHEN** 检查 `app/` 目录结构
- **THEN** `app/controllers/` 目录及其全部文件已被删除，代码库中无任何对 `app.controllers` 的 import

### Requirement: 清理重复 CRUD 基类与死代码

`app/core/crud.py`（`CRUDBase`，仅被已删除的死 controller 引用，与 `BaseRepository` 功能重复）SHALL 删除，`app/repositories/base.py` 的 `BaseRepository` SHALL 保持为唯一 CRUD 基类。

#### Scenario: CRUDBase 不复存在

- **WHEN** 检索代码库中 `CRUDBase` 与 `app.core.crud` 的引用
- **THEN** 无任何匹配结果，`app/core/crud.py` 文件已删除

### Requirement: 对外 API 行为保持不变

本次重构 SHALL NOT 改变任何路由路径、请求/响应结构、鉴权与权限校验行为、错误码语义。

#### Scenario: 回归测试全量通过

- **WHEN** 执行 `uv run python -m pytest app/tests`
- **THEN** 全部既有测试（含认证安全、multipart 上传、日志系统、CLI、设置等 11 个测试文件）通过

### Requirement: 测试依赖隔离语义连续

测试中对依赖实例方法的 patch SHALL 改为「从容器解析实例 + `patch.object`」形式，patch 的对象属性语义 MUST 与改造前的模块命名空间字符串 patch 等价（依托 Singleton 实例唯一性）。

#### Scenario: patch 对象属性对端点生效

- **WHEN** 测试中 `patch.object(container.auth_service(), "update_current_user_profile", new=AsyncMock())` 后调用对应端点
- **THEN** 端点内实际执行的是 mock 方法（容器在端点与测试中解析到同一实例）

