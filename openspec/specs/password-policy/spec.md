# password-policy Specification

## Purpose
TBD - created by archiving change refactor-password-policy. Update Purpose after archive.
## Requirements
### Requirement: 密码策略领域服务化

密码策略逻辑（策略读取/生成/强度校验/评分）SHALL 由 `PasswordPolicyService` 承载并构造注入 `runtime_config`；`app/utils/password.py` SHALL 仅保留纯加密工具与 bootstrap 密码生成器，零容器依赖。

#### Scenario: 策略方法经构造注入读取配置

- **WHEN** 调用 `PasswordPolicyService` 任一策略方法
- **THEN** 策略参数读自注入的 `self.runtime_config.security`（引用读取，热更即时生效），无延迟 import 容器的 hack

#### Scenario: utils 纯净化

- **WHEN** 检查 `app/utils/password.py`
- **THEN** 仅含 bcrypt 工具（`verify_password`/`get_password_hash`/`validate_bcrypt_password_length`）与 `generate_bootstrap_admin_password`（固定字符集），无 `app.core` import

#### Scenario: 消费方注入

- **WHEN** 登录后修改密码、管理员创建/重置用户密码、bootstrap 校验初始管理员密码或前端请求密码策略
- **THEN** 分别经注入的 `password_policy_service` 调用，校验规则与失败文案与重构前一致

#### Scenario: 单元与回归测试全绿

- **WHEN** 运行 `uv run python -m pytest app/tests`
- **THEN** 全部通过（113 基线 + 新增策略服务用例），无跳过

