# Proposal: refactor-bootstrap-package

## Why

整个 `app/` 目录即 server 主体（core/services/repositories/api 是其组织方式），目录结构大体正确。唯一的边界问题：**bootstrap 链路（CLI 播种/运维）的代码混在 server 主体里**——`core/bootstrap.py`（播种编排）与 `cli.py` 中的 bootstrap 命令实现散落在 server 主体的基础设施与调度层中，没有独立的目录边界。

前置变更 `refactor-bootstrap-align` 已将播种代码整理为纯编排层（显式依赖 + 装配根单点解包 + 零 ORM import），本变更是其自然延伸：为 bootstrap 链路建立专属目录，完成链路在目录结构上的显式分离。

## What Changes

1. 新建 `app/bootstrap/` 包：
   - `seeding.py`：原 `core/bootstrap.py` 整体迁入（`bootstrap_database`/`init_*`/`sync_*`/`seed_base_data`/`emit_bootstrap_admin_password`，内容零变化）
   - `operations.py`：`cli.py` 中的 bootstrap 命令编排迁入（`run_with_database_context`/`seed_application_data`/`bootstrap_application_data`/`sync_api_metadata`）
2. `app/cli.py` 收窄为纯调度器：parser 构造 + `serve` 启动 + 命令分发（import 自 `app.bootstrap.operations`）；`run_with_database_context` 等实现删除
3. 删除 `app/core/bootstrap.py`
4. 测试 import 迁移（`test_bootstrap.py`）

### Non-Goals

- **不动 server 主体的任何目录组织**（core/services/repositories/api/application/asgi 原地不动）——整个 app 即 server，无需 server/ 子包
- 不改播种逻辑、CLI 命令行为、Granian 启动字符串（`app.asgi:app`）
- 不动 `core/db_runtime.py`（server lifespan 与 bootstrap 共用，留 core）

## Impact

- **新增**：`app/bootstrap/__init__.py`、`app/bootstrap/seeding.py`、`app/bootstrap/operations.py`
- **删除**：`app/core/bootstrap.py`
- **修改**：`app/cli.py`（收窄）、`app/tests/test_bootstrap.py`（import 路径 + patch 目标）
- **风险**：极低——纯文件搬迁 + import 路径更新，内容零变化；119+4 测试基线与四条 CLI 命令行为锚定
