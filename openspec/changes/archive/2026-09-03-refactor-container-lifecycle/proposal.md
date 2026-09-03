# Proposal: refactor-container-lifecycle

## Why

当前容器以模块级单例 `container = Container()` 存在（container.py 底部），三条链路（server / CLI bootstrap / 测试）隐式共享同一实例：

1. **链路耦合**：测试改 `runtime_config` 状态会影响其他测试文件（容器级 Singleton 全局共享）；CLI 与 server 共享无必要。
2. **import 时序脆弱**：`dependency.py`/`middlewares.py`/`bootstrap.py`/`base/meta.py` 在模块级 import 实例，迫使容器在模块加载期完成实例化，直接导致 `WiringConfiguration` 的自动 wiring 不可用（实例化期 import 环）。
3. **死代码**：`dependency.py` 的 3 个 repo 实例与 `get_page_params` 全库零消费。
4. **直调反模式**：`base/auth.py` 端点直调模块级 `auth_control`（4 处），`base/meta.py` 直调模块级 `container`——绕开依赖注入。

## What Changes

1. **容器类纯净化**：`container.py` 删除模块级实例，类内声明 `wiring_config = WiringConfiguration(modules=[9 个路由模块], auto_wire=False)`。
2. **server 链路**：`create_app()` 内局部创建 `Container()` → 挂 `app.state.container` → `container.wire()`（全库唯一 wiring 点）；lifespan/中间件/Depends 均从 `app.state` 解析。
3. **dependency.py 重写为纯依赖出口**：`get_current_user`/`require_permission` 两个惰性函数（请求期 `request.app.state.container` 解析）+ `CurrentUser`/`RequirePermission` 别名；删除模块级实例、死代码 `get_page_params`、3 个 repo 实例与 re-export。**7 个路由模块的 import 零改动**。
4. **base 域注入化**：`base/auth.py` 端点改 `Annotated[AuthControl, Depends(Provide[Container.auth_control])]`；`base/meta.py` 改注入 `RuntimeConfig`。
5. **中间件去构造依赖**：`HttpAuditLogMiddleware` 改为 dispatch 期从 `request.app.state.container` 解析 `audit_log_repository`（`make_middlewares()` 保持零参签名，测试兼容）。
6. **bootstrap 参数化**：`core/bootstrap.py` 删除 5 个模块级实例，函数签名追加 `container` 参数；`cli.py` 命令内局部创建容器传入。
7. **测试链路自建容器**：8 个测试文件各自模块级 `Container()`（文件内 Singleton 一致性保持 patch 语义，跨文件状态隔离增强）；`test_auth_security`（~15 处实例引用）与 `test_bootstrap`（~8 处 patch 锚点）重写。

### Non-Goals

- 不启用 `auto_wire=True`（测试多容器实例化会重复 wiring 同一路由模块，wrapper 嵌套风险未验证；显式单点 wire 已无环且无损失）。
- 不改任何端点行为、契约、业务逻辑。
- 不引入 request-scoped 容器/子容器。

## Impact

- **修改**（~13 文件）：`container.py`、`dependency.py`、`application.py`、`middlewares.py`、`bootstrap.py`、`cli.py`、`base/auth.py`、`base/meta.py`、8 个测试文件
- **新增**：无
- **风险**：认证/权限每请求经 `app.state` 解析（回归面全库）——单元测试 119 基线 + Apifox 5 用例回归（含鉴权链路 3 例）覆盖；`test_bootstrap`/`test_auth_security` patch 语义重写
