# Proposal: feat-safety-mock-foundation

## Why

LLM Guardian 1.0 前端（代理管理 / API Key / 规则管理 / 安全模型 四页面）需要先于后端落地，重点是样式与交互。本变更为后续两个页面变更建立地基：类型系统、模拟数据层、导航注入、路由与常量。

## What Changes

- `web/src/types/api.ts` 新增安全模块类型：`ProxyConfig`（含 `provider`）、`ApiKeyItem`/`ApiKeyCreated`、`SafetyRuleType`/`RuleTarget`/`ViolateOn`/`PatternPreset`/`AiIntensity`、五类判别联合 `SafetyRuleConfig`、`SafetyRule`、`SafetyModel`、`ProxyRuleBinding`。
- 新增 `web/src/constants/llmProviders.ts`：OpenAI 兼容提供商目录（OpenAI / DeepSeek / Moonshot Kimi / 智谱 GLM / 自定义），含显示名、缩写徽标色、base_url 模板。
- 新增 `web/src/constants/safetySnippets.ts`：AI 规则内置提示词片段（越狱防护 / 暴力危险内容，全文见 docs/UI设计1.0.md 附录 A）。
- 新增 `web/src/mocks/`：模拟数据层——localStorage 持久化内存库（种子数据：2 代理、2 API Key、4 规则、2 安全模型、绑定关系）、随机延迟（200–400ms）、`{code,msg,data}` 信封返回、业务失败模拟（安全模型被引用删除等）。
- `web/src/api/index.ts`：新增 `proxies` / `apiKeys` / `safetyRules` / `safetyModels` 四个命名空间（mock 开启时走 mock 层，后端就绪后一处切换）；`auth.getUserMenu` 响应注入两个新导航分组（模型代理、安全规则），并重排 order 保持 工作台 → 模型代理 → 安全规则 → 系统管理 顺序。
- `web/src/router/index.tsx`：新增 `/proxies` `/api-keys` `/safety/rules` `/safety/models` 四个 PermissionRoute 懒加载路由，指向占位页面（步骤 2/3 替换为真页面）。

## Capabilities

### 新增 capability: `safety-frontend-foundation`

- 前端 mock 数据层与导航注入基础设施，支撑 LLM Guardian 四页面在无后端情况下可开发、可走查。

## Impact

- 影响文件：`web/src/types/api.ts`、`web/src/api/index.ts`、`web/src/router/index.tsx`；新增 `web/src/mocks/*`、`web/src/constants/*`、`web/src/pages/{Proxies,ApiKeys,SafetyRules,SafetyModels}/index.tsx`（占位）。
- 兼容性：现有页面零改动；登录后菜单多两个分组（预期行为）；mock 开关常量 `MOCK_SAFETY_ENABLED = true`，后端就绪后置 false 即整体切回真实请求。
- 风险：菜单注入依赖 `MenuItem` 扩展字段（name/order/is_hidden/children），与 Layout 现有 `StoredMenuNode` 形状一致，无破坏。
