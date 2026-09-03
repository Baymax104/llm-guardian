# container-lifecycle Specification

## Purpose
TBD - created by archiving change refactor-container-lifecycle. Update Purpose after archive.
## Requirements
### Requirement: 容器生命周期链路隔离

DI 容器 SHALL 由各链路在入口处即时创建，模块级共享实例 SHALL 不存在；server 链路容器挂载于 `app.state.container`。

#### Scenario: 容器类纯净

- **WHEN** 检查 `app/core/container.py`
- **THEN** 仅含 `Container` 类定义与 `wiring_config`（9 个路由模块绝对路径，`auto_wire=False`），文件底部无模块级实例

#### Scenario: server 链路运行期创建

- **WHEN** `create_app()` 执行
- **THEN** 局部创建 `Container()` 并挂载 `app.state.container`，随后调用唯一一次 `container.wire()`；lifespan、中间件、Depends 函数均经 `app.state` 解析

#### Scenario: CLI 链路独立容器

- **WHEN** 执行 `bootstrap` / `db upgrade` 命令
- **THEN** 命令入口局部创建容器并以参数传给 `core/bootstrap` 函数；`core/bootstrap.py` 无模块级容器或实例

#### Scenario: 测试链路独立容器

- **WHEN** 运行测试套件
- **THEN** 各测试文件模块级自建 `Container()`，文件内 patch 与被测代码共享同一容器的 Singleton 实例；文件之间容器状态互不影响

### Requirement: dependency.py 纯依赖出口

`app/core/dependency.py` SHALL 仅含惰性依赖函数与别名（`get_current_user`/`require_permission`/`CurrentUser`/`RequirePermission`），零容器 import、零模块级实例；路由模块的 import SHALL 零改动。

#### Scenario: 惰性解析

- **WHEN** 请求命中挂载 `CurrentUser` 或 `RequirePermission` 的端点
- **THEN** 依赖函数在请求期从 `request.app.state.container` 解析 `auth_control`/`permission_control`，认证与权限判定行为、错误码、文案与重构前一致

#### Scenario: 死代码清除

- **WHEN** 检查 `dependency.py`
- **THEN** 3 个 repo 模块级实例、`get_page_params`、AuthControl/PermissionControl re-export 均已删除

### Requirement: base 域注入化

`base/auth.py` 与 `base/meta.py` SHALL 经 `Provide` 注入依赖，不引用模块级容器实例。

#### Scenario: 认证端点注入

- **WHEN** 调用登录/刷新令牌端点
- **THEN** `auth_control` 经 `Annotated[AuthControl, Depends(Provide[Container.auth_control])]` 注入，`get_client_ip`/`enforce_rate_limit` 行为与重构前一致

#### Scenario: 元数据端点注入

- **WHEN** 调用 `app_meta`
- **THEN** `RuntimeConfig` 经 `Provide` 注入，响应结构与值与重构前一致

### Requirement: 中间件请求期解析

审计中间件 SHALL 在 dispatch 期从 `request.app.state.container` 解析 repository，构造函数无容器依赖，`make_middlewares()` 保持零参签名。

#### Scenario: 审计落库链路

- **WHEN** 请求触发审计日志写入
- **THEN** 经请求期解析的 `audit_log_repository.create` 完成，日志字段与重构前一致

### Requirement: 回归基线

本变更 SHALL 保持全部端点行为与契约不变，并以单元测试与接口回归双重门禁验收。

#### Scenario: 单元测试全绿

- **WHEN** 运行 `uv run python -m pytest app/tests`
- **THEN** 全部通过（119 基线），无跳过

#### Scenario: 接口回归全绿

- **WHEN** 运行 Apifox 回归用例（登录/app_meta/用户列表/审计列表/overview）
- **THEN** 5/5 通过，0 断言失败

