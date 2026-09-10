## MODIFIED Requirements

### Requirement: 安全规则管理接口

`/safety_rules` 路由组 SHALL 提供规则 CRUD 与启停；`config` 按 `rule_type` 判别校验五种结构。

#### Scenario: config 判别校验

- **WHEN** 创建/更新规则时提交的 `config` 与 `rule_type` 结构不符（如 `word_list` 缺 `words`、`ai` 缺 `model_id`）
- **THEN** 返回 422 且 msg 指出首个校验错误
- **WHEN** `ai` 规则的 `model_id` 不属于当前用户
- **THEN** 返回 422

#### Scenario: JSON Schema 配置校验

- **WHEN** json 规则提交的 `config.schema` 不是合法 JSON Schema（`check_schema` 不通过）
- **THEN** 返回 422，msg 形如「规则配置无效(schema): ...」
- **WHEN** `config.schema` 缺失或为空对象 `{}` / `null`
- **THEN** 视为纯格式校验规则，保存成功

#### Scenario: 名称唯一与状态

- **WHEN** 创建/更新使用该用户内已存在的规则名
- **THEN** 返回 409「规则名称已被使用，请更换」
- **WHEN** `POST /api/v1/safety_rules/status`
- **THEN** 仅更新 `enabled` 与时间戳

#### Scenario: 引用计数与删除清理

- **WHEN** `GET /api/v1/safety_rules/list`
- **THEN** 每项含 `usage_count`（被代理绑定数）
- **WHEN** 删除规则
- **THEN** 所有代理上对该规则的绑定记录同步移除
