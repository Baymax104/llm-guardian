# Design: refactor-models-split

## Context

`admin.py` 102 行五模型；`system_setting.py` 已是单模型单文件形态。7 个消费文件直接 import 子模块 `app.models.admin`。

## Goals

- 一模型一文件；models 包对外唯一出口 `app.models`
- 零 schema 变化、零迁移

## Non-Goals

- 不动 base/enums/system_setting；不改字段

## Decisions

### D1: 文件划分与内容平移

`user.py`（User）、`role.py`（Role）、`api.py`（Api，import MethodType）、`rate_limit.py`（RateLimitBucket）、`audit_log.py`（AuditLog 含 `to_dict` 与复合索引）。字段/Meta/方法逐字平移。

### D2: `__init__.py` 显式导出

```python
from .api import Api
from .audit_log import AuditLog
from .rate_limit import RateLimitBucket
from .role import Role
from .system_setting import SystemSetting
from .user import User

__all__ = ["Api", "AuditLog", "RateLimitBucket", "Role", "SystemSetting", "User"]
```

Tortoise 模型发现：配置 `apps["models"].models = ["app.models", ...]` 扫描包 `__init__` 暴露的模型类，与内部文件无关。

### D3: 消费方统一走包出口

7 处 `from app.models.admin import X` → `from app.models import X`（bootstrap/user_repository/role_repository/audit_log_repository/api_repository/admin_permission_service/auth_service）。`auth.py` 的 `from app.models import User` 已符合，不动。

### D4: 兼容性论证（为何无迁移）

- 表名由各模型 `Meta.table` 定死，拆文件不改。
- `User.roles = fields.ManyToManyField("models.Role")` 的 `"models.Role"` 是 Tortoise app label（配置键 `apps["models"]`）+ 类名，注册后按 label 查找，与类定义所在模块无关。
- aerich 生成迁移基于模型→DB schema diff，schema 零变化 → `db upgrade` 幂等无操作。

## Risks / Trade-offs

- 极低；全量测试 + 容器导入 + bootstrap 幂等验证兜底。

## Migration Plan

单批原子替换，无部署动作。

## Open Questions

无。
