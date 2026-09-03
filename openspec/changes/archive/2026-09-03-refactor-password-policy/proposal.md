# Proposal: refactor-password-policy

## Why

架构评审 P2：`app/utils/password.py`（223 行）以 `_security_settings()` 函数内延迟 `from app.core.container import container` 的 hack 反向依赖 DI 容器——工具层（utils）不应知道容器存在。根因是 4 个密码策略函数（policy 读取/生成/强度校验/强度评分）本质是运行时安全配置的领域逻辑，却以无状态工具函数形态放在 utils 并靠容器全局取配置。

## What Changes

1. 新建 `app/services/password_service.py`：`PasswordPolicyService(runtime_config)` 承载 4 个策略方法（`get_policy`/`generate_password`/`validate_password_strength`/`get_password_strength_score`），构造注入消除延迟 import hack；容器注册 Singleton。
2. `utils/password.py` 瘦身为纯加密工具（~80 行）：`verify_password`/`get_password_hash`/`validate_bcrypt_password_length` + bootstrap 密码生成器（`generate_bootstrap_admin_password`，固定字符集不依赖运行时配置）——零容器依赖。
3. 消费方注入改造：`AuthService`/`UserAdminService` 构造注入 `password_policy_service`（3 处调用）；`bootstrap.py` 模块级从容器解析（1 处）；`base/profile.py` 的 `password_policy` 端点改为 Annotated 注入（1 处）。
4. 重复的特殊字符集字面量收敛为模块常量。

### Non-Goals

- 不改密码策略规则、生成算法、评分逻辑（逐行平移）。
- 不动 bcrypt 工具函数（verify/hash/length 校验）。

## Impact

- **修改**：`utils/password.py`、`auth_service.py`、`user_admin_service.py`、`core/bootstrap.py`、`core/container.py`、`api/v1/base/profile.py`、`test_bootstrap.py`
- **新增**：`services/password_service.py`
- **风险**：低——行为逐行平移；测试基线锚定
