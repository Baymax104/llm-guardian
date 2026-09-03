# Design: refactor-bootstrap-package

## Context

前置 `refactor-bootstrap-align` 已完成 bootstrap 内部对齐（显式依赖/装配根/零 ORM）。本变更做目录级分离：bootstrap 链路独立成包，server 主体零改动。用户已确认视角：整个 app 即 server 主体，唯一要拆的是 bootstrap 旁路链路。

## Goals

- bootstrap 链路代码（播种 + 命令编排）全部集中于 `app/bootstrap/`
- `cli.py` 收窄为纯调度器
- 内容零变化（纯搬迁）

## Non-Goals

- server 主体目录重组；播种逻辑改动；容器/依赖结构调整

## Decisions

### D1: 目录结构与职责划分

```
app/bootstrap/
  __init__.py     # 空或导出公共 API（保持轻量，不 re-export 全部）
  seeding.py      # 播种域：bootstrap_database/init_*/sync_*/seed_base_data/emit_bootstrap_admin_password
                  # （原 core/bootstrap.py 逐字迁入，含显式依赖签名）
  operations.py   # 命令编排域：run_with_database_context + 三个 async 命令函数
                  # （原 cli.py 实现逐字迁入；每命令自建 Container 的链路隔离语义不变）
```

分层：`cli.py`（调度）→ `operations.py`（命令编排 + 容器生命周期）→ `seeding.py`（播种原语 + 装配根）。

### D2: cli.py 收窄后的形态

```python
from app.bootstrap.operations import bootstrap_application_data, run_with_database_context, seed_application_data, sync_api_metadata

async def execute_async_command(args) -> int:
    ...  # 分发逻辑不变，仅 import 来源变化
def serve() -> None: ...      # 原样保留（Grianian "app.asgi:app"）
def build_parser() -> ...: ...  # 原样保留
def main(argv) -> int: ...     # 原样保留
```

删除：`run_with_database_context`/`seed_application_data`/`bootstrap_application_data`/`sync_api_metadata` 四函数与相关 import（`Container`/`DatabaseRuntime`/`bootstrap_*` 函数）。保留：`serve`/`build_server_options`/`build_parser`/`execute_async_command`/`main`。

### D3: 命名决策

- `seeding.py` 而非 `bootstrap.py`：避免模块名与包名同名（`app.bootstrap.bootstrap`）造成的 import 歧义。
- `operations.py`：对齐 CLI 命令语义（`db seed`/`db sync`/`bootstrap` 的实现层）。
- `__init__.py` 保持 docstring-only：消费方显式 import 子模块（与 repositories/services 包惯例一致）。

### D4: 测试迁移

`test_bootstrap.py`：
- `import app.core.bootstrap as bootstrap` → `import app.bootstrap.seeding as bootstrap`（模块别名不变，patch 目标字符串 `app.bootstrap.seeding.*` 自动跟随）
- 涉及 patch 字符串：`app.core.bootstrap.generate_bootstrap_admin_password` 等 ~7 处 → `app.bootstrap.seeding.*`
- 用例逻辑零变化

### D5: 行为不变量

- 四条 CLI 命令（`serve`/`db upgrade`/`db seed`/`db sync`/`bootstrap`）行为与输出逐字不变
- `python -m app` 入口不变（`__main__.py` → `cli.main`）
- `uv run python -m app bootstrap` 幂等语义不变

## Risks / Trade-offs

- 极低：纯搬迁；123 测试基线 + CLI 幂等冒烟锚定
- 唯一注意点：`app/bootstrap/__init__.py` 不得 import `seeding`（否则包 import 期拉起 aerich/tortoise 依赖链，`from app.bootstrap.operations import ...` 时会经过包 `__init__`）——保持空 docstring 即可

## Migration Plan

单批原子搬迁，无契约/DB 影响。

## Open Questions

无。
