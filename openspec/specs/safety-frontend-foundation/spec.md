# safety-frontend-foundation Specification

## Purpose
TBD - created by archiving change feat-safety-mock-foundation. Update Purpose after archive.
## Requirements
### Requirement: 安全模块前端类型定义

`web/src/types/api.ts` SHALL 定义安全模块全部实体类型，且规则配置为按 `rule_type` 判别的联合类型。

#### Scenario: 代理类型含提供商字段

- **WHEN** 检查 `ProxyConfig` 类型
- **THEN** 含 `slug`（调用标识）、`provider`（提供商 key）、`base_url`、`upstream_model`、`enabled` 字段

#### Scenario: 规则配置判别联合

- **WHEN** 检查 `SafetyRuleConfig`
- **THEN** 为 `WordListConfig | PatternConfig | LengthConfig | JsonConfig | AiConfig` 五类联合，`AiConfig` 含 `model_id`（单一安全模型）、`intensity`、`prompt`

### Requirement: 前端常量目录

提供商目录与提示词片段 SHALL 作为前端常量维护。

#### Scenario: 提供商目录内容

- **WHEN** 检查 `web/src/constants/llmProviders.ts`
- **THEN** 含 OpenAI、DeepSeek、Moonshot Kimi、智谱 GLM 与 `custom`（自定义）五项，每项含 key、显示名、徽标缩写、徽标色与 base_url（custom 无 base_url）

#### Scenario: 提示词片段内容

- **WHEN** 检查 `web/src/constants/safetySnippets.ts`
- **THEN** 仅含「越狱防护」「暴力危险内容」两项，各自携带完整提示词文本

### Requirement: 模拟数据层

前端 SHALL 内置 mock 数据层支撑无后端开发，业务数据经 localStorage 持久化。

#### Scenario: 种子与持久化

- **WHEN** 首次访问且 localStorage 无 `lg-mock-db-v1`
- **THEN** 播种 2 个代理、2 个 API Key、4 条规则（覆盖基础与 AI 类型）、2 个安全模型及代理-规则绑定；CRUD 后刷新页面数据保留

#### Scenario: 业务失败模拟

- **WHEN** 删除被 AI 规则引用的安全模型
- **THEN** mock 返回 `{code:409, msg:"该安全模型仍被 N 条 AI 规则使用"}` 形状的业务失败

#### Scenario: 模拟延迟

- **WHEN** 调用 mock 命名空间任一方法
- **THEN** 存在 200–400ms 随机延迟，页面可呈现加载态

### Requirement: 导航注入与路由占位

前端 SHALL 在菜单响应中注入「模型代理」「安全规则」分组，并提供四个可达路由。

#### Scenario: 登录后导航分组

- **WHEN** 登录成功后检查侧边栏
- **THEN** 顺序为 工作台 → 模型代理（代理管理、API Key）→ 安全规则（规则管理、安全模型）→ 系统管理；icon 使用 iconify 全名

#### Scenario: 路由占位可达

- **WHEN** 分别访问 `/proxies` `/api-keys` `/safety/rules` `/safety/models`
- **THEN** 均渲染占位页面（登录态下），不出现 404

#### Scenario: mock 总开关

- **WHEN** `MOCK_SAFETY_ENABLED` 为 true
- **THEN** 四个新命名空间走 mock 层且菜单注入生效；置 false 后恢复真实请求且菜单恢复后端下发内容

