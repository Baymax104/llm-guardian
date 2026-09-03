# Proposal: refactor-base-routes

## Why

架构评审（P1-3）发现 `app/api/v1/base/base.py` 是五域杂烩：211 行 12 端点混合 auth（登录/刷新/注销）、profile（用户自身信息/改密）、meta（应用元信息）、overview（平台概览）、upload（头像上传）五个关注点。单一职责在路由层失效：改登录逻辑与改个人资料在同一文件冲突，cookie 辅助、multipart 解析、service 转发堆叠。

## What Changes

在**路由路径全部不变**的约束下，将 `base/base.py` 拆为 3 个职责单一的子模块，经 `base/__init__.py` 聚合挂载：

1. `base/auth.py`：`/access_token`、`/refresh_token`、`/logout` + cookie 读写辅助（set/clear_refresh_token_cookie）+ build_public_token_payload——认证 token 三件套
2. `base/profile.py`：`/userinfo`、`/usermenu`、`/userapi`、`/password_policy`、`/update_password`、`/update_profile`（含 multipart 双模式解析辅助）、`/upload_avatar`（头像属个人资料，委托 upload_service）——当前用户自身资料域
3. `base/meta.py`：`/app_meta`、`/overview`——应用元信息与平台概览只读端点
4. `base/__init__.py`：聚合 3 个子 router 为 `base_router`（tags=基础模块，与现状一致）；删除 `base/base.py`
5. `application.py` wire modules 更新为 3 个子模块
6. 测试 import 适配（test_multipart_uploads/test_auth_cookie_security 的 `app.api.v1.base.base` 引用）

### 不变的部分（Non-Goals）

- 所有路由路径、方法、请求/响应契约零变化（前端零感知）
- 不迁移端点到其他域前缀（路径约束）；upload_avatar 不合并入 /upload 域（历史路径兼容）
- base 域不挂 RequirePermission（登录端点必须开放，保持现状）

## Impact

- 新增：base/auth.py、base/profile.py、base/meta.py（3）
- 删除：base/base.py（1）
- 修改：base/__init__.py（聚合）、application.py（wire）、2 个测试文件 import
- 无迁移；风险低（代码逐段平移，无逻辑变更）
