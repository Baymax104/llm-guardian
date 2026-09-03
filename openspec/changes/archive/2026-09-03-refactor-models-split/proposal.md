# Proposal: refactor-models-split

## Why

架构评审 P3：`app/models/admin.py` 一个文件塞五个模型（User/Role/Api/RateLimitBucket/AuditLog），与 RBAC、API 目录、限流、审计四个不同领域混排，定位与审阅成本高。同目录的 `system_setting.py` 已是单模型单文件的正确形态。

## What Changes

1. 按领域一模型一文件拆分：`user.py`/`role.py`/`api.py`/`rate_limit.py`/`audit_log.py`；删除 `admin.py`。
2. `app/models/__init__.py` 改为显式导入 + `__all__`（替代 `from .admin import *`）。
3. 7 个消费文件的 `from app.models.admin import X` 统一改为 `from app.models import X`（models 包对外唯一出口，后续再调整内部文件布局零影响）。

### Non-Goals

- 不改任何字段、Meta、表名、索引——**零 schema 变化、零迁移**。
- 不动 `base.py`/`enums.py`/`system_setting.py`。

## Impact

- **修改**：`models/__init__.py` + 7 个消费文件（import 行）
- **新增/删除**：5 个单模型文件新增，`admin.py` 删除
- **风险**：极低——`Meta.table` 不变；Tortoise 模型发现经包 `__init__`；ManyToMany `"models.Role"` 字符串引用按 Tortoise app label（`apps["models"]`）解析，与文件位置无关；aerich 对比 DB schema 而非文件布局，无迁移产生
