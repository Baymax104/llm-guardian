# Tasks: refactor-models-split

> 实施注记：单批原子替换。
>
> 实施补充记录：
> - 教训：`git rm` 因文件本地修改失败时 `&&` 链断裂，末尾 `|| echo` 输出假阳性「无残留」；产品代码 7 处 import 实际未替换，由 pytest 收集错误暴露后补修。命令链应以显式 rg 验证收尾而非依赖 `||` 兜底输出。
> - 测试文件也有 3 处 `from app.models.admin import`（首次 sed 只扫了产品代码），一并统一到包出口。
> - 验证：119 passed；`db upgrade` 幂等无新迁移；冒烟登录/审计列表/用户列表 200。

## 1. 拆分与导出

- [x] 1.1 新建 `app/models/{user,role,api,rate_limit,audit_log}.py`（逐字平移）；删除 `admin.py`
- [x] 1.2 `app/models/__init__.py` 显式导入 + `__all__`
- [x] 1.3 7 个消费文件 `from app.models.admin import` → `from app.models import`

## 2. 验证

- [x] 2.1 `uv run python -m pytest app/tests` 119 passed
- [x] 2.2 `uv run python -m app db upgrade` 无新迁移；容器导入 OK
- [x] 2.3 rg 终验无 `models.admin` 残留；serve 冒烟登录+审计列表 200
