# Proposal: refactor-bootstrap-align

## Why

bootstrap 链路存在两类形态不齐（架构评审 P3 遗留 + 容器生命周期重构探查确认）：

1. **Service Locator 式 container 透传**：`init_*(container)` 在函数体内任意调用 `container.xxx()`——函数的真实依赖隐藏在体内而非签名上，违反显式依赖原则。
2. **数据访问混合形态**：`init_user_roles`/`sync_default_role_permissions` 完全无容器参数、全 ORM 直连（`Role.filter`/`User.get_or_create`/`Api.all` 等 7 处）；`init_superuser`/`init_roles` 混合使用 repository 判断 + ORM 直连写操作——与「数据访问经 repository 层」的项目约定不一致。

对齐后 bootstrap.py 成为纯编排层（装配根 + 显式依赖函数），为后续与 server 链路的目录结构分离（bootstrap 整体外迁）零包袱铺路。

## What Changes

1. **显式依赖参数**：`init_superuser(user_repository, password_policy_service)`、`init_roles(role_repository)`、`init_user_roles(user_repository, role_repository)`、`sync_default_role_permissions(role_repository, api_repository)`、`refresh_api_metadata(api_admin_service)`——函数体内零 container 调用。
2. **装配根单点解包**：`seed_base_data(container)` 是唯一接触 container 的函数（bootstrap 域 composition root），内部解析具体依赖分发给 init_* 函数。
3. **repository 原语补齐**（4 个）：`UserRepository.get_or_create_superuser`、`UserRepository.add_role`（M2M 追加语义，与既有 `assign_roles` 的 set 语义辨析）、`ApiRepository.list_all_ids`、`RoleRepository.save_update_fields`。
4. **ORM 直连收编**：bootstrap.py 删除 `from app.models import Api, Role, User`，7 处直连全部经 repository。
5. **cli.py 调用形态对齐**：`refresh_api_metadata(container.api_admin_service())`、`sync_default_role_permissions(container.role_repository(), container.api_repository())`。
6. 测试适配：`patch("app.core.bootstrap.User.get_or_create")` ×2 迁移到 repository 原语。

### Non-Goals

- **不做目录结构分离**（bootstrap 外迁独立包）——后续独立变更。
- 不改播种业务逻辑、幂等语义、日志与密码输出行为。
- 不动 `bootstrap_database`（纯 aerich 编排）与 `emit_bootstrap_admin_password`（纯输出）。

## Impact

- **修改**：`app/core/bootstrap.py`、`app/cli.py`、`app/repositories/{user,role,api}_repository.py`、`app/tests/test_bootstrap.py`
- **风险**：低——播种幂等语义有既有测试锚定；repository 新原语逐行平移原 ORM 调用
