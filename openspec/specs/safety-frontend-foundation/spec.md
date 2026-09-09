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

提供商目录与提示词片段 SHALL 作为前端常量维护；提供商图标 SHALL 由统一组件依据目录元数据渲染。

#### Scenario: 提供商目录内容

- **WHEN** 检查 `web/src/constants/llmProviders.ts`
- **THEN** 含 OpenAI、DeepSeek、Moonshot Kimi、智谱 AI、智谱 AI Coding Plan 与 `custom`（自定义）六项，每项含 key、显示名、图标描述与 base_url（custom 无 base_url），且不再以缩写文字和徽标底色作为内置供应商图标

#### Scenario: 品牌图标来源与主题适配

- **WHEN** 渲染 OpenAI、DeepSeek、Moonshot Kimi、智谱 AI 或智谱 AI Coding Plan 的供应商图标
- **THEN** 使用来自 MIT 许可静态资源包 `@lobehub/icons-static-svg` 的品牌 SVG，以本地内联资产托管并在 `SOURCES.md` 记录来源、许可与 SHA-256；Moonshot Kimi 使用 Kimi 产品标识的单色变体，智谱条目使用 Z.ai 标识；单色标识（OpenAI、Z.ai、Kimi）以 `currentColor` 随主题前景色呈现，彩色标识（DeepSeek）在深浅主题下保持品牌原色，且不依赖运行时远程资源

#### Scenario: 智谱 Coding Plan 目录项

- **WHEN** 在提供商 Select 中查看「智谱 AI Coding Plan」
- **THEN** 显示 Z.ai 单色图标，base_url 预填充 `https://open.bigmodel.cn/api/coding/paas/v4`

#### Scenario: 自定义与未知供应商图标

- **WHEN** 渲染 `custom` 或目录中不存在的 provider key
- **THEN** 固定显示 Lucide `BlocksIcon`；`custom` 显示名称「自定义」，未知 key 显示其原始值

#### Scenario: 提示词片段内容

- **WHEN** 检查 `web/src/constants/safetySnippets.ts`
- **THEN** 仅含「越狱防护」「暴力危险内容」两项，各自携带完整提示词文本

### Requirement: 模拟数据层

前端 SHALL 内置 mock 数据层作为可回退的开发后门（localStorage 持久化），默认关闭（`MOCK_SAFETY_ENABLED = false`），安全模块数据请求由真实后端承载。

#### Scenario: 总开关默认真实后端

- **WHEN** 检查 `web/src/mocks/index.ts`
- **THEN** `MOCK_SAFETY_ENABLED` 为 `false`，四个安全命名空间请求 `/api` 真实后端；置回 `true` 可恢复 mock 层（种子播种、localStorage 持久化、200–400ms 模拟延迟、业务失败模拟语义不变）

#### Scenario: 真实后端数据契约

- **WHEN** mock 关闭后操作四个安全页面
- **THEN** 列表/创建/更新/删除/启停/绑定与 API Key 明文一次性展示行为不变，错误提示（409 调用标识/规则名冲突、409 安全模型被引用、422 校验）文案与 mock 阶段一致

### Requirement: 导航注入与路由占位

安全模块导航 SHALL 由后端菜单下发（「模型代理」「安全规则」分组），前端不再注入；四个路由页面保持可达。

#### Scenario: 后端菜单下发

- **WHEN** 登录成功后检查侧边栏（mock 关闭状态）
- **THEN** 顺序为 工作台 → 模型代理（代理管理、API Key）→ 安全规则（规则管理、安全模型）→ 系统管理，分组与图标由 `/base/usermenu` 响应提供

#### Scenario: 路由占位可达

- **WHEN** 分别访问 `/proxies` `/api-keys` `/safety/rules` `/safety/models`
- **THEN** 均渲染对应页面（登录态下），不出现 404

