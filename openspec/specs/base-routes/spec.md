# base-routes Specification

## Purpose
TBD - created by archiving change refactor-base-routes. Update Purpose after archive.
## Requirements
### Requirement: base 路由按关注点分模块

`app/api/v1/base/` SHALL 按职责拆分为 auth/profile/meta 三个子模块，经 `__init__.py` 聚合为单一 `base_router`。

#### Scenario: 模块单一职责

- **WHEN** 检查 `app/api/v1/base/` 目录
- **THEN** 存在 `auth.py`（3 个 token 端点 + cookie 辅助）、`profile.py`（7 个当前用户资料端点）、`meta.py`（2 个元信息端点），`base.py` 不存在

#### Scenario: 聚合挂载保持路径

- **WHEN** 应用启动后请求任一原有路径（如 `/api/v1/base/access_token`、`/api/v1/base/upload_avatar`）
- **THEN** 路由全部可达，前缀仍为 `/api/v1/base`，OpenAPI tags 仍为「基础模块」

### Requirement: API 契约保持

拆分 SHALL NOT 改变任何端点的路径、方法、请求参数与响应结构。

#### Scenario: 契约快照不变

- **WHEN** 对比重构前后 `create_app().openapi()` 的 /api/v1/base 路径集合
- **THEN** 路径集合与每路径的参数/响应 schema 完全一致

### Requirement: wire 覆盖所有子模块

容器 wire SHALL 覆盖 base 包的全部含 `Provide[...]` 注入的子模块。

#### Scenario: 子模块注入生效

- **WHEN** 请求 profile 子模块的 `update_profile` 端点
- **THEN** `Provide[Container.auth_service]`/`Provide[Container.upload_service]` 被解析为容器实例（无 Provide 对象泄漏错误）

### Requirement: 测试引用迁移

测试中对 base 路由模块的 import SHALL 指向新子模块路径。

#### Scenario: 测试全绿

- **WHEN** 运行全量 `uv run python -m pytest app/tests`
- **THEN** 全部通过，无 `app.api.v1.base.base` 残留引用

