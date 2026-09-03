# Tasks: refactor-container-lifecycle

> 实施注记：组 1-4 为原子批次（容器类删实例与全部消费点切换必须同批完成，否则 import 即失败）；组 5-6 依赖组 1-4。
>
> 实施补充记录：
> - **关键教训（6.2 排障）**：`WiringConfiguration(modules=[...])` 的 `modules` **不递归包**——写包名（如 `app.api.v1.auditlog`）只 patch 包 `__init__` 命名空间，端点所在的 `.py` 子模块漏网，运行期表现为挂 `RequirePermission` 的路由 500（`'Provide' object has no attribute 'xxx'`）；必须写精确子模块路径（`app.api.v1.auditlog.auditlog`）。递归覆盖需用 `packages=` 参数（walk_packages）。
> - 类级 provider 与实例级 provider 已验证克隆隔离（`Container.x is not c.providers["x"]`、两容器 Singleton 不同实例）——链路隔离语义成立。
> - application.py 顶部 6 个路由模块 import 已删（wire 走字符串配置、register_routers 经 init_app 自含 import）。
> - cli.py 新增 `sync_api_metadata()` 包装（db sync 命令传容器给参数化的 refresh_api_metadata）。
> - 最终验证：119 passed；冒烟 7/7（含无 token 401 惰性链路）；Apifox 5/5 全过 0 断言失败；rg 三零终验通过。
> - **后续调整（用户指示）**：`CurrentUser`/`RequirePermission` 别名在全部调用处展开——9 文件 ~45 处改为 `Annotated[User, Depends(get_current_user)]` 与 `Depends(require_permission)` 字面形态；`dependency.py` 仅保留两个依赖函数（~28 行），别名定义删除。验证：119 passed + 冒烟 4/4（登录/userinfo/user list/无 token 401）。

## 1. 容器类与依赖出口（原子批次）

- [x] 1.1 `app/core/container.py`：删底部 `container = Container()`；类内加 `wiring_config = containers.WiringConfiguration(modules=[9 个路由模块绝对路径], auto_wire=False)`
- [x] 1.2 `app/core/dependency.py` 重写：`get_current_user`/`require_permission` 惰性函数 + `CurrentUser`/`RequirePermission` 别名；删 3 repo 实例、`get_page_params`、模块级 auth 实例、re-export、容器 import

## 2. server 链路（原子批次）

- [x] 2.1 `app/application.py`：`create_app()` 内 `container = Container()` → `app.state.container = container` → 路由注册后 `container.wire()`（删旧 wire 行与本地导入）；lifespan 改经 `app.state.container`
- [x] 2.2 `app/core/middlewares.py`：删顶部容器 import与 `__init__` 解析；`after_request` 改 `request.app.state.container.audit_log_repository()`
- [x] 2.3 `app/api/v1/base/auth.py`：两端点追加 `@inject` + `Annotated[AuthControl, Depends(Provide[Container.auth_control])]`，4 处直调改注入引用
- [x] 2.4 `app/api/v1/base/meta.py`：`app_meta` 改 `@inject` + 注入 `RuntimeConfig`；删 `container` import

## 3. CLI 链路（原子批次）

- [x] 3.1 `app/core/bootstrap.py`：删 5 个模块级实例与容器 import；被 cli 调用的函数签名追加 `container` 参数，函数体改 `container.xxx()`
- [x] 3.2 `app/cli.py`：命令入口局部 `container = Container()` 并传参；`ensure_defaults` 两处调用改局部容器

## 4. 批次验证

- [x] 4.1 `uv run python -c "import app.application"` 通过；`uv run python -m pytest app/tests -q`（预期仅 test_auth_security/test_bootstrap 失败，进入组 5）

## 5. 测试适配

- [x] 5.1 8 个测试文件：`from app.core.container import Container` + 模块级 `container = Container()`
- [x] 5.2 `test_auth_security.py`：`auth_control`/`permission_control` 改从自建容器解析（~15 处）
- [x] 5.3 `test_bootstrap.py`：patch 锚点 `app.core.bootstrap.*` 改 patch 自建容器实例；EnsureDefaults 用例传参适配
- [x] 5.4 全量 `uv run python -m pytest app/tests` 119 passed

## 6. 端到端验证

- [x] 6.1 serve 冒烟：登录/userinfo/app_meta/overview/upload_avatar/logout 全 200；审计日志正常落库；CLI `bootstrap` 命令正常运行
- [x] 6.2 Apifox 回归 5 用例（410214316/410565300/410565301/410565302/410565304）全过；树杀进程
- [x] 6.3 对照 spec.md 复核；rg 终验：全库无 `from app.core.container import.*\bcontainer\b`（模块级实例引用清零）、`container.py` 无底部实例、`dependency.py` 无 `app.core.container` import
