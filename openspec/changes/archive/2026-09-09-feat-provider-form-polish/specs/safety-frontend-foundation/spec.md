## MODIFIED Requirements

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
