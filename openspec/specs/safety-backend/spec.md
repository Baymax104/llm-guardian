# safety-backend Specification

## Purpose
TBD - created by archiving change feat-safety-backend. Update Purpose after archive.
## Requirements
### Requirement: 安全模块数据模型与用户隔离

后端 SHALL 以独立数据表存储代理、代理-规则绑定、API Key、安全规则与安全模型，全部实体通过 `user_id` 外键实现用户级隔离（超级管理员亦不可访问其他用户实体）。

#### Scenario: 表结构

- **WHEN** 检查迁移后的数据库
- **THEN** 存在 `proxy`（含 slug/base_url/upstream_api_key/upstream_model/enabled，`user+slug` 唯一）、`proxy_rule`（`proxy+rule` 唯一）、`api_key`（key 全局唯一）、`safety_rule`（config JSON，`user+name` 唯一）、`safety_model` 五张表，均含 `user_id` 外键与时间戳

#### Scenario: 隔离查询

- **WHEN** 任一安全模块管理接口收到请求
- **THEN** 列表、详情、更新、删除与唯一性检查均以当前登录用户为过滤范围，跨用户 id 操作返回 404

#### Scenario: 密钥不回显

- **WHEN** 代理或安全模型列表/详情返回数据
- **THEN** 不包含 `upstream_api_key` / `api_key` 明文字段；编辑提交留空表示保持原值

### Requirement: 代理管理接口

`/proxies` 路由组 SHALL 提供代理 CRUD、启停与规则绑定管理，请求/响应形状与前端 API 客户端契约一致。

#### Scenario: 列表与创建

- **WHEN** `GET /api/v1/proxies/list`
- **THEN** 返回当前用户全部代理（不含上游密钥），每项含 `rule_count`（绑定规则数）
- **WHEN** `POST /api/v1/proxies/create` 提交已在该用户内存在的 `slug`
- **THEN** 返回 409「调用标识已被使用，请更换」

#### Scenario: 更新与启停

- **WHEN** `POST /api/v1/proxies/update` 且 `upstream_api_key` 为空/缺省
- **THEN** 其余字段更新而上游密钥保持不变
- **WHEN** `POST /api/v1/proxies/status` 切换 `enabled`
- **THEN** 仅更新启停与时间戳

#### Scenario: 绑定管理

- **WHEN** `GET /api/v1/proxies/bindings?proxy_id=N` / `POST /api/v1/proxies/bindings`
- **THEN** 读取返回 `{rule_ids:[...]}`；保存为全量替换，且仅允许绑定属于当前用户的规则

#### Scenario: 删除级联

- **WHEN** `DELETE /api/v1/proxies/delete?proxy_id=N`
- **THEN** 代理与其全部规则绑定记录一并删除

### Requirement: API Key 管理接口

`/api_keys` 路由组 SHALL 提供用户级调用密钥的创建与删除；明文仅创建响应一次性返回，列表仅展示掩码。

#### Scenario: 创建一次性明文

- **WHEN** `POST /api/v1/api_keys/create` 提交 `{name}`
- **THEN** 生成 `lg-` 前缀 + 48 位十六进制密钥，响应 data 含 `key` 明文与 `masked_key`（如 `lg-8f3d…b2a7`）；该明文此后不再可得

#### Scenario: 列表与删除

- **WHEN** `GET /api/v1/api_keys/list`
- **THEN** 仅返回 id/name/masked_key/created_at，不含明文
- **WHEN** `DELETE /api/v1/api_keys/delete?key_id=N`
- **THEN** 删除该密钥，其后使用该密钥调用代理端点被拒绝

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

### Requirement: 安全模型管理接口

`/safety_models` 路由组 SHALL 提供审核模型配置 CRUD；被 AI 规则引用时删除被 409 拦截。

#### Scenario: 引用计数与删除保护

- **WHEN** `GET /api/v1/safety_models/list`
- **THEN** 每项含 `usage_count`（被 AI 规则引用数）且不含 `api_key`
- **WHEN** 删除被 N（N>0）条 AI 规则引用的安全模型
- **THEN** 返回 409「该安全模型仍被 N 条 AI 规则使用」

#### Scenario: 密钥留空保持

- **WHEN** `POST /api/v1/safety_models/update` 且 `api_key` 为空/缺省
- **THEN** 其余字段更新而密钥保持不变

### Requirement: 安全模块导航菜单

后端菜单 SHALL 向所有登录用户下发「模型代理」与「安全规则」两个一级分组。

#### Scenario: 菜单结构

- **WHEN** 任一登录用户请求 `/base/usermenu`
- **THEN** 菜单含「模型代理」（/proxy → 代理管理 /proxies、API Key /api-keys）与「安全规则」（/safety → 规则管理 /safety/rules、安全模型 /safety/models）分组，图标为 iconify 全名，顺序位于系统管理之前

#### Scenario: 存量普通用户角色补齐

- **WHEN** bootstrap 执行时普通用户角色的 menu_paths 未包含安全模块叶子路径
- **THEN** 幂等并入这些路径，普通用户重新登录后可见安全模块菜单

