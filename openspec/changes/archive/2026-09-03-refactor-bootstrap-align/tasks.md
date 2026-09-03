# Tasks: refactor-bootstrap-align

> 实施注记：组 1-2 为原子批次（原语新增与 bootstrap 改写必须同批完成）。
>
> 实施补充记录：
> - design D2 的 5 个原语全部落地（get_or_create_superuser/add_role/list_user_roles/list_all_ids/save_update_fields）。
> - `init_user_roles` 的超管查询改用 `get_by_username` + `is_superuser` 判断上移（原 `User.filter(username=..., is_superuser=True)`，用户名唯一故等价）。
> - 幂等冒烟采用 `DB_FILE=<临时库> uv run python -m app bootstrap` 方式（env 覆盖指向临时库文件），零风险不动开发库；全新播种 7 步全通 + 篡改 app_title 后重跑不被覆盖。
> - 测试基线：123 passed（119 + 新增 4 个原语用例）。

## 1. repository 原语

- [x] 1.1 `UserRepository`：新增 `get_or_create_superuser(username, defaults)`、`add_role(user, role)`（M2M 追加语义）、`list_user_roles(user)`（逐行平移原 ORM 调用）
- [x] 1.2 `RoleRepository`：新增 `save_update_fields(role, fields)`
- [x] 1.3 `ApiRepository`：新增 `list_all_ids()`

## 2. bootstrap 改写（原子批次）

- [x] 2.1 `app/core/bootstrap.py`：五个函数改显式依赖签名（体内零 container）；`seed_base_data(container)` 装配根单点解包；`sync_default_role_permissions`/`init_user_roles` 补依赖参数；ORM 直连 7 处收编到原语；删 `from app.models import`；`init_roles`/`init_superuser` 返回值简化为 None；`ensure_database_connection` 守卫保留
- [x] 2.2 `app/cli.py`：三个数据命令调用形态对齐（`refresh_api_metadata(container.api_admin_service())` 等）
- [x] 2.3 批次验证：`uv run python -m pytest app/tests`（预期 test_bootstrap 的 `User.get_or_create` patch 用例失败）

## 3. 测试适配与新增

- [x] 3.1 `test_bootstrap.py`：`patch("app.core.bootstrap.User.get_or_create")` ×2 → `patch.object(container.user_repository(), "get_or_create_superuser", ...)`；init_superuser 直调改双参数形态
- [x] 3.2 新增原语用例：`add_role` 追加语义（mock user.roles.add）、`save_update_fields`/`list_all_ids` 调用形态
- [x] 3.3 全量 `uv run python -m pytest app/tests` 通过

## 4. 端到端验证

- [x] 4.1 bootstrap 幂等冒烟：全新库 bootstrap 播种成功 → 重复执行不覆盖（验证管理员/角色/配置播种与「INITIAL ADMIN PASSWORD」输出流程）
- [x] 4.2 rg 终验：bootstrap.py 无 `from app.models`、无 `container\.`（seed_base_data 装配根除外）；cli.py 无形态不一致调用
