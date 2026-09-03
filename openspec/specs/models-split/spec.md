# models-split Specification

## Purpose
TBD - created by archiving change refactor-models-split. Update Purpose after archive.
## Requirements
### Requirement: 模型按领域单文件组织

ORM 模型 SHALL 按领域一模型一文件组织；`app/models/__init__.py` SHALL 显式导出全部模型作为包唯一出口；消费方 SHALL 仅经 `from app.models import X` 引用。

#### Scenario: 单文件单模型

- **WHEN** 查看 `app/models/` 目录
- **THEN** `user.py`/`role.py`/`api.py`/`rate_limit.py`/`audit_log.py`/`system_setting.py` 各含一个模型，字段与 `Meta.table` 与拆分前逐字一致

#### Scenario: 零 schema 变化

- **WHEN** 拆分后执行 `uv run python -m app db upgrade`
- **THEN** 无新增迁移（aerich 检测不到 schema diff），现有数据库直接可用

#### Scenario: 包出口唯一

- **WHEN** 全库检索模型引用
- **THEN** 无 `from app.models.admin import` 残留，全部经 `app.models` 包出口

#### Scenario: 单元测试全绿

- **WHEN** 运行 `uv run python -m pytest app/tests`
- **THEN** 119 passed 基线保持

