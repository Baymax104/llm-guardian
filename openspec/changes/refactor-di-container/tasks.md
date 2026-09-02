# 任务清单：refactor-di-container

> 实施约定：每个任务组（`## N.`）完成后运行 `uv run python -m pytest app/tests` 并作为一个独立提交（按仓库规范 `<emoji> <type>(<scope>): <English imperative>`），保证可逐阶段回滚。

## 1. 依赖与容器骨架（纯增量）

- [x] 1.1 `uv add "dependency-injector>=4.45"`，确认 pyproject.toml 与 uv.lock 更新
- [x] 1.2 新建 `app/core/container.py`：定义 `Container`（4 个 repository Singleton + 7 个 service Singleton，构造注入依赖，见 design.md D1），底部 `container = Container()`；容器内只 import 各子模块的类，不 import `app/repositories/__init__` / `app/services/__init__`
- [x] 1.3 验证：`uv run python -c "from app.core.container import container; s1 = container.user_admin_service(); s2 = container.user_admin_service(); assert s1 is s2"` 通过，且各 service 持有的 repo 与容器解析实例为同一对象（依赖任务组 4 的构造注入，延后执行）——已验证 `container.auth_service() is container.auth_service()` 为 True

## 2. 死代码清理（独立提交）

- [x] 2.1 删除 `app/controllers/user.py`、`app/controllers/role.py`、`app/controllers/api.py`
- [x] 2.2 删除 `app/core/crud.py`（`CRUDBase`）
- [x] 2.3 全库检索确认无 `app.controllers`（除 `controllers/upload.py`、`__init__.py` 本身）、`CRUDBase`、`app.core.crud` 残留引用（另修复 `controllers/__init__.py` 的死 re-export）
- [x] 2.4 运行全量测试确认通过（此阶段 upload_controller 仍在原位，测试不受影响）——81 passed

## 3. upload 合并重构

- [x] 3.1 将 `app/controllers/upload.py` 的 `UploadController` 全部逻辑（含模块级 `oss2` 条件 import 与 `OSS_AVAILABLE` 常量、图片转 WebP、OSS/本地存储操作）迁入 `app/services/upload_service.py` 的 `UploadService` 类，新增 `__init__(self, system_setting_service)`；`get_storage_settings()` 改为 `await self.system_setting_service.get_runtime_storage_settings()`
- [x] 3.2 删除 `app/controllers/` 目录剩余文件（`upload.py`、`__init__.py`），目录整体移除
- [x] 3.3 修复 `test_system_settings.py`：`app.controllers.upload.OSS_AVAILABLE` patch 目标改为 `app.services.upload_service.OSS_AVAILABLE`，`upload_controller` 引用改为从容器解析的 `upload_service`
- [x] 3.4 运行全量测试（重点 `test_multipart_uploads.py`、`test_system_settings.py`）确认通过

## 4. repository / service 容器化（构造注入 + 删单例）

- [x] 4.1 四个 service（`admin_permission` / `auth` / `api_admin` / `system_setting`）改为构造注入签名，删除模块底部单例行，方法内 `self.xxx` 替换原模块级引用
- [x] 4.2 `role_admin_service` / `user_admin_service` 同法改造（依赖 repo + `admin_permission_service`；`user_admin_service` 对 `auth_service` 模块 `USER_RESPONSE_EXCLUDED_FIELDS` 的常量 import 保留）
- [x] 4.3 四个 repository 模块删除底部单例行
- [x] 4.4 清理 `app/repositories/__init__.py` 与 `app/services/__init__.py`：删除实例 re-export（保留类导出或置空）
- [x] 4.5 修复非路由消费点：`app/core/dependency.py`（3 行模块级 `container.xxx()` 取 repo）、`app/core/bootstrap.py`（repo ×2 + `api_admin_service`）、`app/application.py`（lifespan 中 `system_setting_service`）；类结构与行为不动——另将 `system_setting_service.py` 的 `AuthControl` import 延迟至 `refresh_runtime_state` 方法内，打破 `dependency → container → service → dependency` 循环

## 5. 路由层 Depends 注入与 wire

- [x] 5.1 六个路由模块（`base.py` / `users.py` / `roles.py` / `apis.py` / `upload.py` / `system_settings.py`）全部端点改为 `Annotated[XxxService, Depends(Provide[Container.xxx])]` 参数注入，删除模块级 service 单例 import（`base.py` 与 `system_settings.py` 各注入 2 个 service）——实施中发现端点必须叠加 `@inject` 装饰器（置于 `@router` 之下），否则 router 注册的是原函数、wire 无法生效（详见 design.md D2 补充）；`Annotated` 注入参数必须置于带默认值的 `Query`/`File`/`Cookie` 参数之前
- [x] 5.2 `application.py` 的 `create_app()` 中在路由模块 import 后调用 `container.wire(modules=[六个路由模块])`
- [x] 5.3 验证无遗漏：检索 `app/api/v1/` 下无 `from app.services import` / 单例 import 残留；`auditlog.py` 保持不动

## 6. 测试适配（patch 目标机械替换）

- [x] 6.1 `test_user_admin_service.py`（~30 处）与 `test_role_admin_service.py`（~15 处）：`patch("app.services.X.y_repo.method")` → 从容器取 service 实例 + `patch.object(service.y_repo, "method", ...)`
- [x] 6.2 `test_auth_security.py`（~10 处，含 `app.core.dependency.user_repository.*`）：同样改为 `patch.object` 容器解析实例——`app.core.dependency.*` 的 patch 字符串因模块级名字保留而无需改动
- [x] 6.3 `test_multipart_uploads.py`（~8 处）：`app.api.v1.base.base.auth_service.xxx` / `base.upload_service.xxx` → `patch.object(container.auth_service()/.upload_service(), "xxx", ...)`——直接调用 handler 的用例需显式传入注入参数
- [x] 6.4 `test_bootstrap.py`（~10 处）：`app.core.bootstrap.user_repository.*` → `patch.object` 从 `app.core.bootstrap` 命名空间取实例——bootstrap 保留模块级名字后原 patch 字符串依然有效，无需改动
- [x] 6.5 全量 `uv run python -m pytest app/tests` 通过（11 个测试文件全绿）——81 passed

## 7. 端到端验证与收尾

- [x] 7.1 `uv run python -m app bootstrap` 正常完成（CLI 装配路径）
- [x] 7.2 `uv run python -m app serve` 冒烟：登录 → `GET /api/v1/base/userinfo` → `GET /api/v1/user/list`（验证 Depends 注入端点收到 service 实例而非 Provider 对象）；`POST /api/v1/base/upload_avatar` 上传一张图片验证 upload 合并路径——全部 200，头像上传返回 `.webp` URL
- [x] 7.3 对照 `specs/di-container/spec.md` 逐条 Requirement 复核（单例出口清零、controllers 目录不存在、CRUDBase 无引用、路由模块无单例 import）——rg 终验全部通过
