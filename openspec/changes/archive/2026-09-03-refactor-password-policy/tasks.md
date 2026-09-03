# Tasks: refactor-password-policy

> 实施注记：组 1-2 为原子批次。
>
> 实施补充记录：
> - 特殊字符集正则改为 `f"[{re.escape(SPECIAL_CHARACTERS)}]"`（原两处字面量收敛；re.escape 在字符类内语义等价且更安全）。
> - 冒烟注意：`POST /api/v1/user/create` 需带 `email` 字段；弱密码返回 `{"code":422,"msg":"密码强度不足: 密码必须包含至少一个大写字母"}` 与原行为一致。
> - 测试基线：119 passed（113 + 新增 test_password_service.py 6 用例）。

## 1. 策略服务与容器

- [x] 1.1 新建 `app/services/password_service.py`：`PasswordPolicyService(runtime_config)` 四方法逐行平移 + `SPECIAL_CHARACTERS` 常量收敛
- [x] 1.2 `app/core/container.py`：注册 `password_policy_service` Singleton；`auth_service`/`user_admin_service` 接线

## 2. utils 瘦身与消费方切换（原子批次）

- [x] 2.1 `app/utils/password.py`：删 4 个策略函数与 `_security_settings`，保留 bcrypt 三函数 + bootstrap 生成器
- [x] 2.2 `auth_service.py`/`user_admin_service.py`：构造注入 + 3 处调用改 `self.password_policy_service.validate_password_strength`
- [x] 2.3 `core/bootstrap.py`：模块级 `password_policy_service = container.password_policy_service()`，line 60 调用改
- [x] 2.4 `base/profile.py`：`password_policy` 端点注入 service 调 `get_policy()`
- [x] 2.5 批次验证：`uv run python -m pytest app/tests`（预期 test_bootstrap 的 validate patch 失败）

## 3. 测试适配与新增

- [x] 3.1 `test_bootstrap.py`：`patch("app.core.bootstrap.validate_password_strength")` → `patch("app.core.bootstrap.password_policy_service.validate_password_strength")`（两处）
- [x] 3.2 新建 `test_password_service.py`：policy 读取/生成满足字符类/校验失败文案/评分建议
- [x] 3.3 全量 `uv run python -m pytest app/tests` 通过

## 4. 端到端验证

- [x] 4.1 serve 冒烟：`password_policy` 端点返回 5 键策略；创建弱密码用户被拒文案一致
- [x] 4.2 rg 终验：`utils/password.py` 无 `app.core` import；全库无 `_security_settings` 残留
