# Design: refactor-base-routes

## Context

`base/base.py` 12 端点跨 5 个关注点。路由路径受前端契约约束不可变（/api/v1/base/*），拆分只能在 base 包内做模块级分离。

## Goals

- 每个子模块单一职责（auth / profile / meta）
- 路由路径、响应契约、OpenAPI tags 零变化
- 测试 import 平滑迁移

## Non-Goals

- 不改端点行为（逐段平移，含 multipart 双模式解析）
- 不做权限模型调整

## Decisions

### D1 子模块划分与聚合

```
app/api/v1/base/
├── __init__.py   # 聚合 base_router = auth + profile + meta（tags=["基础模块"]）
├── auth.py       # access_token / refresh_token / logout + cookie 辅助 + token payload 辅助
├── profile.py    # userinfo / usermenu / userapi / password_policy / update_password / update_profile / upload_avatar
└── meta.py       # app_meta / overview
```

- 每个子模块独立 `router = APIRouter()`；`__init__.py` 依次 `include_router`（与现状单文件内注册顺序一致，保证 OpenAPI 文档顺序稳定）
- `base/base.py` 删除

### D2 依赖归属

- auth.py：auth_service、auth_control（登录限流）、settings（cookie 配置）
- profile.py：auth_service、upload_service（update_profile 头像替换 + upload_avatar）、get_password_policy
- meta.py：container（app_meta 读 runtime_config）、overview_service（任务 3 产物）

### D3 wire 与测试适配

- `application.py`：`container.wire(modules=[apis, auditlog, base, roles, system_settings, upload, users])` 中 base 替换为显式 `base.auth, base.profile, base.meta`（wire 不递归包内子模块，须显式列出）
- import 适配：
  - `test_multipart_uploads.py`: `from app.api.v1.base.base import update_user_profile` → `from app.api.v1.base.profile import update_user_profile`
  - `test_auth_cookie_security.py`: `from app.api.v1.base.base import build_public_token_payload, ...` → `from app.api.v1.base.auth import ...`

### D4 平移保真

- 端点函数体逐行平移（含 docstring 与 summary），不做顺带清理
- cookie 辅助的 path="/api" 等细节保持

## Risks / Trade-offs

- OpenAPI 文档顺序：include 顺序固定为原文件端点顺序（access_token → refresh_token → app_meta → userinfo → ... → logout 的注册序）。拆分后按子模块聚合顺序可能重排——Apifox 重新导入会看到顺序变化，属可接受（集合不变）

## Migration Plan

纯重构。Apifox 接口定义需在完成后重新导出导入（AGENTS.md 规范）。

## Open Questions

无。
