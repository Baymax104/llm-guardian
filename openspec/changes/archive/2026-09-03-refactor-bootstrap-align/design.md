# Design: refactor-bootstrap-align

## Context

bootstrap.py 189 行 9 函数现状：2 个纯函数（bootstrap_database/emit）+ 1 个标杆（refresh_api_metadata(container)→api_admin_service）+ 4 个混合/直连（见 proposal 矩阵）。消费方仅 cli.py。测试锚点：`patch("app.core.bootstrap.User.get_or_create")` ×2 + `patch.object(container.user_repository(), ...)`。

用户已拍板：显式依赖参数原则 + 方案 A（seed_base_data 作装配根单点解包）。

## Goals

- init_* 函数签名即依赖清单，体内零 container 调用
- bootstrap.py 零 ORM import，数据访问全经 repository
- 播种幂等语义、日志行为逐字不变

## Non-Goals

- 目录分离（后续变更）；播种逻辑重构；aerich/输出函数改动

## Decisions

### D1: 显式依赖签名 + 装配根

```python
async def seed_base_data(container: Container) -> None:
    """Composition root: 解析具体依赖分发（bootstrap 域唯一接触 container 处）。"""
    await init_roles(container.role_repository())
    await init_superuser(container.user_repository(), container.password_policy_service())
    await init_user_roles(container.user_repository(), container.role_repository())

async def init_superuser(user_repository: UserRepository, password_policy_service: PasswordPolicyService) -> User | None: ...
async def init_roles(role_repository: RoleRepository) -> tuple[Role | None, Role | None]: ...
async def init_user_roles(user_repository: UserRepository, role_repository: RoleRepository) -> None: ...
async def sync_default_role_permissions(role_repository: RoleRepository, api_repository: ApiRepository) -> None: ...
async def refresh_api_metadata(api_admin_service: ApiAdminService) -> None: ...
```

- `ensure_database_connection()` 守卫保留在各入口函数（链路守卫职责，非数据访问）。
- 返回值类型注解保留 `User | None`/`tuple[Role | None, Role | None]`（类型来自模型，import 类型注解允许？——**不允许**：目标为 `from __future__ import annotations` 下类型注解字符串化，但 `Role`/`User` 作为返回类型仍需 import。**折中**：返回值改为领域语义类型——init_roles 返回 `tuple[Role | None, Role | None]` 的消费方是谁？seed_base_data 内部不消费返回值；init_user_roles 独立查询。**结论：返回值简化为 None**（返回值仅用于早期版本的日志/测试，现无消费方），模型 import 随之删除）。

### D2: repository 原语（4 个，逐行平移）

| 原语 | 平移来源 | 语义说明 |
|------|---------|---------|
| `UserRepository.get_or_create_superuser(username, defaults)` | `User.get_or_create(username=..., defaults=...)` | 返回 `(User, created)`；defaults 构造留在 bootstrap（含密码 hash 策略） |
| `UserRepository.add_role(user, role)` | `admin_user.roles.add(admin_role)` | **M2M 追加语义**；与既有 `assign_roles`（clear+重建，set 语义）不同，不可混用；调用前由 bootstrap 判断 `has_role`（`user.roles.all()` 检查上移为 `UserRepository.has_role_name(user, role_name)`？——**简化**：原代码 `any(role.name == "管理员" for role in user_roles)` 逻辑保留在 bootstrap，`user.roles.all()` 经新原语 `UserRepository.list_user_roles(user)` 访问） |
| `ApiRepository.list_all_ids()` | `Api.all().values_list("id", flat=True)` | 返回 `list[int]` |
| `RoleRepository.save_update_fields(role, fields)` | `role.save(update_fields=fields)` | 模型实例保存原语；`updated_at` 追加逻辑留 bootstrap |

补充：`UserRepository.list_user_roles(user)`（`user.roles.all()`）——M2M 关系访问收编。合计 5 个新原语。

角色创建：`init_roles` 用既有 `BaseRepository.create(dict)`（RoleRepository 继承）。管理员查询：`get_by_name`（Role）/`get_by_username`（User）既有 ✓（is_superuser 判断上移到 bootstrap 逻辑层）。

### D3: cli.py 调用形态

```python
async def seed_application_data() -> None:
    container = Container()
    await seed_base_data(container)
    await sync_default_role_permissions(container.role_repository(), container.api_repository())
    await container.system_setting_service().ensure_defaults()

async def bootstrap_application_data() -> None:
    container = Container()
    await seed_base_data(container)
    await refresh_api_metadata(container.api_admin_service())
    await sync_default_role_permissions(container.role_repository(), container.api_repository())
    await container.system_setting_service().ensure_defaults()

async def sync_api_metadata() -> None:
    container = Container()
    await refresh_api_metadata(container.api_admin_service())
```

cli 是链路装配点：调用具体函数时就地解析具体依赖（与 seed_base_data 装配根精神一致，container 不穿越函数边界）。

### D4: 测试适配（test_bootstrap.py）

- `patch("app.core.bootstrap.User.get_or_create", new=get_or_create_mock)` → `patch.object(container.user_repository(), "get_or_create_superuser", new=...)`；断言 `await_args` 形态改为 `(username="admin", defaults={...})`（原 username 作 kwargs → 新原语同名 kwargs，断言几乎不变）
- init_superuser 直调形态：`await bootstrap.init_superuser(container.user_repository(), container.password_policy_service())`
- 新增原语单测（追加到 test_bootstrap 或新建 test 文件）：`add_role` 追加语义（mock user.roles）、`save_update_fields`、`list_all_ids` 调用形态

### D5: 行为不变量（回归基准）

- 幂等语义：已存在数据不覆盖（exists_any 守卫/created 判断/updated_fields 守卫逐字保留）
- 日志文案与触发时机逐字保留
- 生成密码输出流程（emit_bootstrap_admin_password）不变
- `db upgrade`/`db seed`/`db sync`/`bootstrap` 四命令行为不变

## Risks / Trade-offs

- 低风险：逐行平移 + 幂等测试锚定 + 冒烟（全新库 bootstrap→重复 bootstrap 幂等）
- trade-off：`save_update_fields(role, fields)` 是「实例保存」原语而非纯 dict 更新——保留模型实例操作（部分字段保存语义 `update_fields` 用 BaseRepository.update 的 exclude_unset 无法表达），接受此低层原语

## Migration Plan

单批原子替换，无契约/DB 影响。

## Open Questions

无。
