# bootstrap-align Specification

## Purpose
TBD - created by archiving change refactor-bootstrap-align. Update Purpose after archive.
## Requirements
### Requirement: bootstrap 显式依赖注入

bootstrap 编排函数 SHALL 以具体 repository/service 作为参数，函数体内不得调用 container；container 仅允许出现在装配根 `seed_base_data(container)` 与 CLI 命令装配点。

#### Scenario: 函数签名即依赖清单

- **WHEN** 查看 `init_superuser`/`init_roles`/`init_user_roles`/`sync_default_role_permissions`/`refresh_api_metadata` 的签名与实现
- **THEN** 参数为所需的具体依赖（如 `user_repository, password_policy_service`），体内无 `container.` 调用

#### Scenario: 装配根单点解包

- **WHEN** 调用 `seed_base_data(container)`
- **THEN** container 解析仅发生在该函数内一次，分发具体依赖给 init_* 子函数

### Requirement: bootstrap 零 ORM 直连

bootstrap.py SHALL 不 import ORM 模型，全部数据访问经 repository 原语完成。

#### Scenario: 模型 import 清零

- **WHEN** 检查 `app/core/bootstrap.py` 的 import
- **THEN** 无 `from app.models import ...`；数据操作经 `UserRepository`/`RoleRepository`/`ApiRepository` 原语

#### Scenario: repository 原语承载原语义

- **WHEN** 播种执行管理员创建、角色创建、M2M 角色追加、API 权限同步
- **THEN** 对应原语 `get_or_create_superuser`/`create`/`add_role`（追加语义，区别于 `assign_roles` 的 set 语义）/`list_all_ids` 逐行平移原 ORM 行为

### Requirement: 播种行为不变量

重构 SHALL 保持播种幂等语义、日志文案、密码生成输出流程与四条 CLI 命令行为完全不变。

#### Scenario: 幂等语义保持

- **WHEN** 全新库执行 bootstrap 后重复执行
- **THEN** 已存在数据不被覆盖（exists_any 守卫/created 判断/updated_fields 守卫行为与重构前一致）

#### Scenario: 单元测试全绿

- **WHEN** 运行 `uv run python -m pytest app/tests`
- **THEN** 119 基线保持全绿（含迁移后的 test_bootstrap 用例与新增原语用例）

