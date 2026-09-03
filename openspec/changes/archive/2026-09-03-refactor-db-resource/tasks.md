# Tasks: refactor-db-resource

> 实施注记：组 1-3 为原子批次（工厂/容器/lifespan/包装器必须同批完成）。
>
> 实施补充记录：
> - lifespan 启动失败路径：init 失败时异常向外抛（外层 try/except logger.error + raise 结构保留），此时 finally 尚未注册（yield 未到达）故 shutdown 不会误触发。
> - cli.py 零改动：命令函数虽改为收 container 参数，但分发处 `run_with_database_context(seed_application_data)` 传函数引用的形态不变。
> - 冒烟：临时库 bootstrap 播种+幂等+db seed/sync 全通；serve 登录 200、user/list 200、审计落库新增（total 204，中间件 activate→repository 链路验证）；9987 树杀彻底释放。
> - 测试基线：123 passed。

## 1. 资源工厂与容器注册

- [x] 1.1 `app/core/db_runtime.py`：新增 `init_database_runtime()` asynccontextmanager 工厂（init 失败兜底平移）；`DatabaseRuntime` 删 `initialize`/`close`，`initialized` 简化为 `Tortoise._inited` 只读视图，保留 `activate()`
- [x] 1.2 `app/core/container.py`：注册 `db_runtime = providers.Resource(init_database_runtime)`

## 2. 两链路切换（原子批次）

- [x] 2.1 `app/application.py` lifespan：`await container.init_resources()` → `app.state.db_runtime = await container.db_runtime()` → finally `await asyncio.shield(container.shutdown_resources())`；运行时配置加载逻辑不变
- [x] 2.2 `app/bootstrap/operations.py`：`run_with_database_context` 变身（`operation(container)` 签名 + 容器创建上收 + init/shutdown_resources）；三个命令函数退化（删自建 Container，改收 container 参数）
- [x] 2.3 批次验证：`uv run python -m pytest app/tests` 123 passed

## 3. 端到端验证

- [x] 3.1 CLI 冒烟：临时库 `bootstrap` 全新播种 + 重复幂等 + `db seed`/`db sync` 正常
- [x] 3.2 serve 冒烟：启动无异常 + 登录 200 + 请求后审计落库（中间件 activate 链路）；树杀 + 端口验证
- [x] 3.3 rg 终验：全库无 `DatabaseRuntime()` 直建残留（工厂外）；`initialize(`/`close(` 无调用残留
