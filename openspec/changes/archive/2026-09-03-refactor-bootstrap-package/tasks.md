# Tasks: refactor-bootstrap-package

> 实施注记：单批原子搬迁（内容零变化）。
>
> 实施补充记录：
> - 意外发现：seeding.py 工作区版本的 `bootstrap_database` 中 aerich Command 关闭调用为 `aclose()`（aerich 0.9.2 正式 API，`close` 为兼容别名），测试 mock 原锚定 `close` 已同步改为 `aclose`。
> - 冒烟：临时库（`DB_FILE=db-smoke-pkg.sqlite3`）全新 bootstrap 播种全通 + 重复执行幂等 + `db sync` 正常；`serve` 启动登录 200（server 链路零影响），9988 树杀彻底释放。
> - 测试基线：123 passed。

## 1. 包建立与代码迁入

- [x] 1.1 新建 `app/bootstrap/__init__.py`（docstring-only，不 import 子模块——避免包加载期拉起 aerich/tortoise 依赖链）
- [x] 1.2 `git mv app/core/bootstrap.py app/bootstrap/seeding.py`（内容零变化）
- [x] 1.3 新建 `app/bootstrap/operations.py`：`run_with_database_context` + 三个命令函数自 `cli.py` 逐字迁入（import 自带）

## 2. 消费方切换

- [x] 2.1 `app/cli.py`：删四函数与 `Container`/`DatabaseRuntime`/bootstrap 函数 import；`execute_async_command` 改 import 自 `app.bootstrap.operations`；serve/parser/main 原样
- [x] 2.2 `app/tests/test_bootstrap.py`：`import app.core.bootstrap as bootstrap` → `app.bootstrap.seeding`；patch 字符串 ~7 处 `app.core.bootstrap.*` → `app.bootstrap.seeding.*`

## 3. 验证

- [x] 3.1 `uv run python -m pytest app/tests` 123 passed
- [x] 3.2 rg 终验：`core.bootstrap` 全库零残留；`app/core/` 无 bootstrap 文件；`cli.py` 无 Container/DatabaseRuntime import
- [x] 3.3 CLI 冒烟：`DB_FILE=<临时库> uv run python -m app bootstrap` 全新播种 + 重复执行幂等；`uv run python -m app db sync` 正常；serve 正常启动登录（树杀+端口验证）
