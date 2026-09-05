# Design: feat-safety-mock-foundation

## Context

docs/需求文档1.0.md 与 docs/UI设计1.0.md 已定稿。后端接口尚未实现，前端需以模拟数据先行交付样式与交互。现有前端为全 TS + shadcn/ui，页面模式：数据表格 + Dialog 表单 + Toast；菜单由后端 seed（`app/services/navigation.py`）经 `auth.getUserMenu` 下发，前端存 sessionStorage（`userMenus`），Layout 以 `StoredMenuNode`（MenuItem 扩展）渲染，icon 用 iconify 全名（`<Icon icon="lucide:xxx" />`）。

## Goals / Non-Goals

- Goals：类型/常量/mock 层/导航注入/路由占位一次就位，让后续页面变更只写页面。
- Non-Goals：真实后端对接、代理网关端点、页面本体（步骤 2/3）。

## Decisions

### D1. mock 拦截点放在 api/index.ts 命名空间内部

页面只调用 `api.proxies.getList()` 这类方法；方法内部 `MOCK_SAFETY_ENABLED ? mockFn() : http.get(...)`。理由：单一切换点、页面代码与真实接入时完全一致、不引入 axios 适配器或 MSW 等新依赖。

### D2. mock 数据库 = 内存对象 + localStorage 持久化

`web/src/mocks/db.ts` 维护 `{ proxies, apiKeys, rules, safetyModels, bindings }`，key `lg-mock-db-v1`；首访播种、CRUD 即时写回、页面刷新数据保留（交互走查更真实）。所有读操作返回深拷贝，防止页面直接改库。

### D3. 菜单注入在 `auth.getUserMenu` 响应上追加

真实登录仍走后端（鉴权链路不变）；拿到真实菜单后：深拷贝 → 按 UI 设计插入「模型代理」（/proxy → /proxies、/api-keys）与「安全规则」（/safety → /safety/rules、/safety/models）两个分组 → 全量 reindex order（工作台 < 模型代理 < 安全规则 < 系统管理 < 其余）。非超管用户同样注入（新模块是用户级能力，不依赖角色授权），PermissionRoute 校验自然通过。

### D4. 提供商目录与提示词片段为前端常量

`llmProviders`（key/label/short 徽标文字/badgeColor/baseUrl）与 `safetySnippets`（key/label/全文）。品牌图标 1.0 用**缩写圆形徽标**（如 OpenAI → "OA"，品牌色底），不引入 SVG 品牌 path，后续版本可替换。安全模型与代理共用同一目录。

### D5. mock 延迟与业务失败语义

- 每个操作 `await delay(200~400ms)`，让 loading/骨架屏状态真实可见。
- 成功返回 `{ code: 200, msg: 'ok', data }`；业务失败返回 `{ code: 409, msg: '...' }`（如删除被引用的安全模型、调用标识重复），页面按现有 `response.code === 200` 模式处理。

### D6. 占位页

四页面建 `web/src/pages/{Proxies,ApiKeys,SafetyRules,SafetyModels}/index.tsx`，渲染标题 + Empty 占位，挂上路由。步骤 2/3 直接覆写为真实现。

## Risks / Trade-offs

- sessionStorage 菜单在登录时写入：已登录的旧会话需重新登录才见新导航（开发期可接受）。
- mock 层与未来后端字段若漂移，靠 types/api.ts 单一类型源约束。

## Migration Plan

后端就绪后：将 `MOCK_SAFETY_ENABLED` 置 false → 删除 `web/src/mocks/`（或保留为开发工具）→ 真实命名空间方法已就位，页面零改动。

## Open Questions

无（需求四轮澄清 + UI 稿已定稿）。
