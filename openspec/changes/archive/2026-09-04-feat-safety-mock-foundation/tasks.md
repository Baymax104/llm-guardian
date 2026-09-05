# Tasks: feat-safety-mock-foundation

## 1. 类型与常量

- [x] 1.1 `web/src/types/api.ts` 新增安全模块类型（ProxyConfig/ApiKeyItem/ApiKeyCreated/SafetyRuleType/RuleTarget/ViolateOn/PatternPreset/AiIntensity/五类 config 判别联合/SafetyRule/SafetyModel/ProxyRuleBinding）
- [x] 1.2 新增 `web/src/constants/llmProviders.ts`（OpenAI/DeepSeek/Moonshot Kimi/智谱 GLM/自定义，含徽标缩写与品牌色）
- [x] 1.3 新增 `web/src/constants/safetySnippets.ts`（越狱防护/暴力危险内容，全文按 UI 稿附录 A）

## 2. mock 数据层

- [x] 2.1 `web/src/mocks/index.ts`：MOCK_SAFETY_ENABLED 开关、delay、envelope 帮助函数（另 re-export menu/db 导出）
- [x] 2.2 `web/src/mocks/db.ts`：localStorage 持久化内存库 + 种子数据（2 代理、2 Key、4 规则、2 安全模型、绑定关系）+ CRUD + 派生计数（rule_count/usage_count）
- [x] 2.3 `web/src/mocks/menu.ts`：菜单注入（两个分组 + reindex order）

## 3. api 与路由接入

- [x] 3.1 `web/src/api/index.ts`：新增 proxies/apiKeys/safetyRules/safetyModels 命名空间（mock 双轨）；getUserMenu 注入
- [x] 3.2 `web/src/router/index.tsx`：四路由（PermissionRoute + 懒加载占位页）

## 4. 验证

- [x] 4.1 三绿：pnpm typecheck / lint / build（typecheck 0 错 / lint 0 错 / build 6.63s 通过）
- [ ] 4.2 agent-browser 冒烟：登录后侧边栏出现「模型代理/安全规则」分组，四个占位路由可达（完整交互冒烟延后至步骤 2/3 页面完成后统一执行）

## 实施注记

- mock 层实现细节与设计一致：拦截点在 api 命名空间内部（单一切换点），localStorage key `lg-mock-db-v1` 首访播种。
- 实现小修：`listApiKeys` 用显式字段挑选替代解构 rename（规避 no-unused-vars 对 `{ key: _key, ...rest }` 的误报）；`getUserMenu` 需显式泛型 `http.get<ApiEnvelope<MenuItem[]>>` 以通过 strict 检查。
- 4.2 完整冒烟（含菜单注入与四路由可达性）与步骤 2/3 的页面交互冒烟合并执行。
