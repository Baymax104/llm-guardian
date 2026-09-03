# Tasks: refactor-base-routes

> 实施注记：任务组 1-2 为原子批次（子模块新建、旧文件删除、wire 更新、测试适配同批完成）。

## 1. 子模块拆分（原子批次）

- [x] 1.1 新建 `app/api/v1/base/auth.py`：access_token/refresh_token/logout 三端点 + set_refresh_token_cookie/clear_refresh_token_cookie/build_public_token_payload 辅助（逐行平移）
- [x] 1.2 新建 `app/api/v1/base/profile.py`：userinfo/usermenu/userapi/password_policy/update_password/update_profile/upload_avatar 七端点 + _form_str_or_none/_build_profile_update 辅助（逐行平移）
- [x] 1.3 新建 `app/api/v1/base/meta.py`：app_meta/overview 两端点（逐行平移）
- [x] 1.4 重写 `app/api/v1/base/__init__.py`：聚合 3 子 router（注册顺序=原端点顺序）；删除 `base/base.py`
- [x] 1.5 `application.py` wire：base 替换为 base.auth/base.profile/base.meta

## 2. 测试与验证

- [x] 2.1 测试 import 适配：test_multipart_uploads.py（update_user_profile）、test_auth_cookie_security.py（cookie/token 辅助）
- [x] 2.2 全量 `uv run python -m pytest app/tests` 通过
- [x] 2.3 契约快照对比：重构前后 openapi() 的 /api/v1/base 路径集合与 schema 一致（脚本对比）
- [x] 2.4 serve 冒烟：access_token/userinfo/app_meta/overview/upload_avatar 五类端点各验一次
