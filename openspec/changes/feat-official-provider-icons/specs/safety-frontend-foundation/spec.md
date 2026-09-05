## MODIFIED Requirements

### Requirement: 前端常量目录

提供商目录与提示词片段 SHALL 作为前端常量维护；提供商图标 SHALL 由统一组件依据目录元数据渲染。

#### Scenario: 提供商目录内容

- **WHEN** 检查 `web/src/constants/llmProviders.ts`
- **THEN** 含 OpenAI、DeepSeek、Moonshot Kimi、智谱 GLM 与 `custom`（自定义）五项，每项含 key、显示名、图标描述与 base_url（custom 无 base_url），且不再以缩写文字和徽标底色作为内置供应商图标

#### Scenario: 官方品牌图标来源

- **WHEN** 渲染 OpenAI、DeepSeek、Moonshot Kimi 或智谱 GLM 的供应商图标
- **THEN** 使用本地托管且来源可追溯的官方资源，保持原始比例和颜色，不依赖运行时远程资源或第三方品牌图标集合

#### Scenario: 自定义与未知供应商图标

- **WHEN** 渲染 `custom` 或目录中不存在的 provider key
- **THEN** 固定显示 Lucide `BlocksIcon`；`custom` 显示名称「自定义」，未知 key 显示其原始值

#### Scenario: 提示词片段内容

- **WHEN** 检查 `web/src/constants/safetySnippets.ts`
- **THEN** 仅含「越狱防护」「暴力危险内容」两项，各自携带完整提示词文本
