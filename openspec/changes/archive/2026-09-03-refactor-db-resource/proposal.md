# Proposal: refactor-db-resource

## Why

`DatabaseRuntime` 目前以手工方式管理 DB 生命周期：server 链路在 lifespan 里 `initialize()` → `activate()` → finally `close()`（asyncio.shield）；bootstrap 链路在 `run_with_database_context` 里临时实例 + 同样的手工编排。容器体系（dependency-injector）已有 `Resource` provider 且完整支持 async（`@asynccontextmanager` 初始化器 + `await container.init_resources()/shutdown_resources()`）——DB 作为典型 eager 资源，其生命周期应声明式挂载到容器，补上容器体系最后一块生命周期拼图。

## What Changes

1. 新增 `init_database_runtime()` asynccontextmanager 资源工厂（init 失败兜底平移自现状 `initialize()`），`Container` 注册 `db_runtime = providers.Resource(...)`。
2. `DatabaseRuntime` 类瘦身：删除 `initialize`/`close`（生命周期归 Resource 工厂），保留 `initialized` 视图与 `activate()`（中间件每请求检查用）；docstring 注明「进程级 Tortoise 的容器视图」。
3. server 链路：lifespan 改 `await container.init_resources()` → `app.state.db_runtime = await container.db_runtime()` → finally `await asyncio.shield(container.shutdown_resources())`；中间件取值路径零改动。
4. bootstrap 链路：`run_with_database_context` 变身为容器资源生命周期包装器（签名 `operation(container)`，容器创建上收）；三个命令函数退化为容器注入的纯编排（不再自建 Container）。

### Non-Goals

- 不改 `activate()` 的 per-request 语义（中间件零改动）
- 不引入第二个 Resource（本变更只验证模式，为未来资源留挂载点）
- 不动 seeding.py（`ensure_database_connection` 直查 `Tortoise._inited` 的链路守卫保持）

## Impact

- **修改**：`app/core/db_runtime.py`（+工厂/−两方法）、`app/core/container.py`（+Resource 注册）、`app/application.py`（lifespan）、`app/bootstrap/operations.py`（包装器变身 + 命令函数退化）
- **零改动**：中间件、cli.py、seeding.py、全部测试（测试不 init DB，Resource 惰性不触发）
- **风险**：低——init 失败清理路径逐行平移；123 测试基线 + bootstrap 幂等冒烟 + serve 登录冒烟锚定
