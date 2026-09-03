# bootstrap-package Specification

## Purpose
TBD - created by archiving change refactor-bootstrap-package. Update Purpose after archive.
## Requirements
### Requirement: bootstrap 链路独立目录

bootstrap 链路的全部代码（播种编排与命令编排）SHALL 集中于 `app/bootstrap/` 专用目录，与 server 主体（core/services/api 等）在目录结构上显式分离。

#### Scenario: 播种代码归位

- **WHEN** 查看 `app/bootstrap/seeding.py`
- **THEN** 包含原 `core/bootstrap.py` 的全部函数（bootstrap_database/init_*/sync_*/seed_base_data/emit），显式依赖签名与装配根形态保持 `refactor-bootstrap-align` 后的状态

#### Scenario: 命令编排归位

- **WHEN** 查看 `app/bootstrap/operations.py`
- **THEN** 包含 `run_with_database_context` 与三个命令函数（seed_application_data/bootstrap_application_data/sync_api_metadata），每命令自建 Container 的链路隔离语义不变

#### Scenario: server 主体零残留

- **WHEN** 检索 server 主体（core/ 及 app 根）
- **THEN** `app/core/bootstrap.py` 不存在，无任何模块 import 它

### Requirement: cli 纯调度器形态

`app/cli.py` SHALL 仅保留命令调度职责（parser 构造、serve 启动、命令分发），bootstrap 命令实现经 `app.bootstrap.operations` 引入。

#### Scenario: 调度器职责边界

- **WHEN** 查看 `app/cli.py`
- **THEN** 不含容器创建、DB 上下文管理或播种实现；`execute_async_command` 分发到的函数全部来自 `app.bootstrap.operations`

### Requirement: 行为不变量

目录分离 SHALL 保持 CLI 命令行为、应用入口与测试基线完全不变。

#### Scenario: 命令行为不变

- **WHEN** 执行 `uv run python -m app bootstrap`（全新库与重复执行）
- **THEN** 播种步骤、幂等语义、控制台输出与分离前逐字一致

#### Scenario: 测试全绿

- **WHEN** 运行 `uv run python -m pytest app/tests`
- **THEN** 123 passed 基线保持

