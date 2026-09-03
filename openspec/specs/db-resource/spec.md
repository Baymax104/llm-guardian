# db-resource Specification

## Purpose
TBD - created by archiving change refactor-db-resource. Update Purpose after archive.
## Requirements
### Requirement: 数据库资源容器化管理

Tortoise 数据库生命周期 SHALL 以 `providers.Resource`（asynccontextmanager 工厂）声明式挂载容器，由 `init_resources`/`shutdown_resources` 驱动；server 与 bootstrap 两链路采用统一形态。

#### Scenario: 资源工厂生命周期

- **WHEN** 容器执行 `await container.init_resources()`
- **THEN** 工厂完成 `Tortoise.init`；init 失败时清理连接后抛出原异常（不残留半初始化状态）
- **WHEN** 容器执行 `await container.shutdown_resources()`
- **THEN** 全部连接关闭（`connections.close_all(discard=True)`）且全局初始化标志复位

#### Scenario: server 链路统一形态

- **WHEN** 应用 lifespan 启动与关闭
- **THEN** 分别执行 `await container.init_resources()` 与 finally 中 `await asyncio.shield(container.shutdown_resources())`；`app.state.db_runtime` 经 `await container.db_runtime()` 解析，中间件取值路径不变

#### Scenario: bootstrap 包装器变身

- **WHEN** CLI 数据命令执行
- **THEN** `run_with_database_context(operation)` 创建容器并驱动资源生命周期，命令函数以 `operation(container)` 形式接收容器注入且不自建容器

### Requirement: DatabaseRuntime 类职责收窄

`DatabaseRuntime` SHALL 仅保留运行时视图职责（`initialized` 只读视图 + `activate()` 每请求检查），初始化与关闭逻辑移除（归资源工厂）。

#### Scenario: 类瘦身

- **WHEN** 查看 `app/core/db_runtime.py`
- **THEN** 无 `initialize`/`close` 方法；工厂 docstring 注明「进程级 Tortoise 状态的容器视图」

### Requirement: 行为不变量

Resource 化 SHALL 保持两链路行为完全不变。

#### Scenario: 测试与冒烟基线

- **WHEN** 运行 `uv run python -m pytest app/tests` 与 CLI/serve 冒烟
- **THEN** 123 passed 基线保持；bootstrap 幂等、`db seed`/`db sync`、serve 登录行为与改造前一致

