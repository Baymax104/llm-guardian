# Design: refactor-db-resource

## Context

官方文档确认：`providers.Resource` 接受 `@asynccontextmanager` 初始化器；含 async 资源时 `init_resources`/`shutdown_resources` 必须 await；provider 调用（`await container.db_runtime()`）返回缓存实例。现状消费矩阵：server lifespan / bootstrap run_with_database_context / 中间件（经 app.state）。

## Goals

- DB 生命周期声明式挂载容器（eager Resource 语义）
- server/bootstrap 两链路生命周期形态统一（init_resources/shutdown_resources）
- 消除命令函数各自创建容器与手工 initialize/close 样板

## Non-Goals

- activate() 语义改动；seeding 守卫改动；多 Resource 演进

## Decisions

### D1: 资源工厂与类瘦身

```python
# app/core/db_runtime.py
@asynccontextmanager
async def init_database_runtime() -> AsyncIterator[DatabaseRuntime]:
    """Container-managed Tortoise lifecycle.

    Note: the yielded runtime is a per-container view over the
    process-global Tortoise state (Tortoise._inited is global).
    """
    try:
        await Tortoise.init(config=settings.tortoise_orm)
    except Exception:
        await connections.close_all(discard=True)
        raise
    yield DatabaseRuntime()
    await connections.close_all(discard=True)

# Container
db_runtime = providers.Resource(init_database_runtime)
```

- init 失败兜底（close_all 后 raise）逐行平移自现 `initialize()` 的 except 分支。
- `DatabaseRuntime` 类删除 `initialize`/`close`；保留 `initialized` 属性（双标志视图）与 `activate()`（ensure + yield）。`_initialized` 实例标志逻辑随初始化职责消失简化为只读 `Tortoise._inited` 视图。

### D2: server 链路（lifespan）

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_logging()
    container = app.state.container
    await container.init_resources()
    app.state.db_runtime = await container.db_runtime()
    try:
        async with app.state.db_runtime.activate():
            # 运行时配置加载（现状逻辑不变）
        yield
    finally:
        await asyncio.shield(container.shutdown_resources())
```

- `app.state.db_runtime` 传递与中间件取值零改动。
- shutdown 沿用 shield 语义（CancelledError 路径下仍尽力关连接）。

### D3: bootstrap 链路（包装器变身）

```python
async def run_with_database_context(operation: Callable[[Container], Awaitable[None]]) -> None:
    container = Container()
    await container.init_resources()
    try:
        await operation(container)
    finally:
        await container.shutdown_resources()

async def seed_application_data(container: Container) -> None:
    await seed_base_data(container)
    await sync_default_role_permissions(container.role_repository(), container.api_repository())
    await container.system_setting_service().ensure_defaults()
# bootstrap_application_data / sync_api_metadata 同模式退化
```

- cli.py 分发零变化；命令函数退化为容器注入的纯编排（与 seeding 显式依赖哲学对齐）。
- 命名决策：函数名保留 `run_with_database_context`（语义仍准确——「在 DB 资源上下文中执行」）。

### D4: Tortoise 全局性错配的文档化

Resource 声明的是容器私有资源，实际管理的是进程级 `Tortoise._inited`。同进程单容器（server 或 CLI 命令各自进程模型）下无冲突；工厂 docstring 显式注明「per-container view over process-global state」，防止未来多容器误用。

### D5: 测试影响评估（零）

- 测试模块级 `Container()` 不调用 `init_resources` → Resource 不触发 → service 解析路径不依赖 db_runtime provider（无 service 注入 DatabaseRuntime）✓
- `test_log_system`/`test_bootstrap` 等不触 DB 的用例不受影响；123 基线保持

## Risks / Trade-offs

- **init_resources 批量语义**：未来多 Resource 无法单独 init——资源统一生命周期是目标语义，接受
- **CancelledError 路径**：`shutdown_resources` 经 shield 包装保持现状语义
- trade-off：lifespan 从「自持 DatabaseRuntime」变为「依赖容器资源」——耦合方向正确（装配根持资源）

## Migration Plan

单批原子替换；冒烟覆盖 server 登录链路 + bootstrap 幂等 + db seed/sync。

## Open Questions

无。
