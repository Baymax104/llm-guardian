# Design: refactor-password-policy

## Context

`utils/password.py` 的 `_security_settings()` 延迟 import 容器是配置分离阶段（refactor-config-separation）留下的防环 hack。调用点：`auth_service.py:127`、`user_admin_service.py:86,177`、`bootstrap.py:60`、`profile.py`（get_password_policy 端点）。

## Goals

- utils/password 零容器依赖（纯函数）
- 策略逻辑以 service 形态构造注入，与项目 DI 模式一致
- 行为逐行平移不变

## Non-Goals

- 不改算法与规则；不做密码策略缓存优化

## Decisions

### D1: PasswordPolicyService 承载策略，构造注入 runtime_config

```python
class PasswordPolicyService:
    def __init__(self, runtime_config: RuntimeConfig) -> None:
        self.runtime_config = runtime_config

    def get_policy(self) -> dict: ...
    def generate_password(self, length: int | None = None) -> str: ...
    def validate_password_strength(self, password: str) -> tuple[bool, str]: ...
    def get_password_strength_score(self, password: str) -> dict: ...
```

- 原 `_security_settings()` → `self.runtime_config.security`（引用读取，热更即时生效语义不变）。
- 模块级 `SPECIAL_CHARACTERS = '!@#$%^&*(),.?":{}|<>'` 常量收敛（原两处重复字面量）。
- `validate_password_strength` 内部继续调用 `utils.validate_bcrypt_password_length`（纯工具，不复制）。
- 容器：`password_policy_service = providers.Singleton(PasswordPolicyService, runtime_config=runtime_config)`。

### D2: utils/password.py 瘦身为纯加密工具

保留：`BCRYPT_MAX_PASSWORD_BYTES`/`validate_bcrypt_password_length`/`verify_password`/`get_password_hash` + `BOOTSTRAP_*` 常量/`generate_bootstrap_admin_password`（固定数字+符号字符集，不读运行时配置——bootstrap CLI 场景无容器 lifespan，独立可测）。

删除：`_security_settings`/`get_password_policy`/`generate_password`/`validate_password_strength`/`get_password_strength_score`。

### D3: 消费方注入

- `AuthService.__init__` 追加 `password_policy_service`；line 127 调用改 `self.password_policy_service.validate_password_strength(...)`。
- `UserAdminService.__init__` 同；line 86/177 两处调用改。
- `core/bootstrap.py`：沿用该文件既有模式（模块级 `xxx = container.xxx()`，如 role_repository），加 `password_policy_service = container.password_policy_service()`；line 60 调用改。bootstrap 是 CLI 场景，容器 runtime_config 为出厂默认——与现状语义一致（现状延迟 import 容器也是拿出厂默认实例）。
- `base/profile.py` `password_policy` 端点：`Annotated[PasswordPolicyService, Depends(Provide[Container.password_policy_service])]` 注入 + `@inject`，调 `get_policy()`。
- 容器接线：`auth_service`/`user_admin_service` 的 Singleton 定义加 `password_policy_service=password_policy_service`。

### D4: 测试适配

- `test_bootstrap.py`：`patch("app.core.bootstrap.validate_password_strength")` → `patch.object(bootstrap_module.password_policy_service, "validate_password_strength")`（或 patch 模块级名字保持字符串形式：`patch("app.core.bootstrap.password_policy_service.validate_password_strength")`——采用后者，改动最小）。
- `test_user_admin_service.py` 的 `get_password_hash, verify_password` import 不动（仍在 utils）。
- 新增 `test_password_service.py`：policy 读取、生成密码满足各字符类、强度校验失败文案、评分建议（patch runtime_config.security 或构造自定义 RuntimeConfig）。

## Risks / Trade-offs

- 低风险：全部逐行平移；113 基线 + 新增用例锚定。

## Migration Plan

单批原子替换，无契约/DB/前端影响。

## Open Questions

无。
