# Design: feat-safety-proxy-pages

## Context

mock 层（db.ts 菜单种子）已提供 proxies/apiKeys 的全部 CRUD 与绑定接口；本变更只做页面层。UI 组件全部复用现有 shadcn TSX（Table/Dialog/Sheet/Switch/Select/Badge/Empty/Button/Input/Label）与业务组件（ConfirmDialog）；提示统一 useErrorHandler。占位页直接覆写。

## Goals / Non-Goals

- Goals: 代理管理页五类交互（列表/启停/编辑/接入信息/规则绑定）+ API Key 页（创建一次性展示）按 UI 稿 1:1 落地；类型安全（types/api.ts 已有全部 DTO）。
- Non-Goals: 不改 mock 层数据结构；不做真实请求；不做响应式移动端特调（跟随现有页面栅格）。

## Decisions

### D1 页面数据流：一次全量拉取 + 本地刷新

页面挂载拉取 `proxies.getList()`（mock 全量返回），每次 CRUD 成功后重新拉取（保持与未来后端分页接口的替换弹性）。加载态用 Skeleton 表格行；错误走 handleError。

### D2 编辑弹窗表单状态

`ProxyFormValues` 本地 useState + `Partial<Record<field, string>>` 错误对象；客户端校验三项：名称非空、slug 正则+非空、模型 ID 非空；自定义提供商时 base_url 需合法 URL。编辑时 API Key 输入留空表示不修改（placeholder「留空表示保持不变」），提交时仅非空才带 upstream_api_key 字段（mock 层已兼容可选字段）。

### D3 提供商选择交互

内置提供商（openai/deepseek/moonshot/zhipu）选中即自动填充只读 base_url（回显 constants/llmProviders.ts 的 baseUrl）；切到自定义时 base_url 变可输入。表格与弹窗中的提供商展示统一用 `ProviderBadge` 局部组件（缩写圆形徽标+名称），徽标色复用 llmProviders.badgeClass。

### D4 接入信息弹窗

只读展示三段：端点 URL（`{origin}/proxy/v1/chat/completions`，origin 取 window.location.origin）、model 取值（slug，mono+复制）、鉴权（`Authorization: Bearer <API Key>` 说明）。curl 示例 mono 代码块 + 复制按钮，模板按当前代理 slug 生成。复制统一 navigator.clipboard + toast「已复制」。

### D5 规则绑定抽屉

Sheet side="right"，顶部固定门控图示（横向 flex：调用方→输入规则(IN)→上游模型→输出规则(OUT)→调用方，节点用 Badge/边框卡片+箭头字符），下方按规则的判定对象分「输入规则/输出规则」两组 checkbox 列表（规则名+类型 badge；停用规则 opacity-50 + 「已停用」标记，仍可勾选）。选中集合来自 `proxies.getBindings(proxyId)`，保存调 `updateBindings`。抽屉打开时单独拉规则列表（safetyRules.getList）。

### D6 API Key 一次性展示态

新建弹窗保持受控 open，提交成功后不在原弹窗展示，而是切换到第二个 Dialog（不可点击遮罩关闭、仅「我已保存，关闭」按钮），内含完整 key（mono、可断行）+复制按钮+警示文案。关闭后刷新列表。这避免「表单态/展示态」混在一个弹窗的状态纠缠。

## Risks / Trade-offs

- mock 全量刷新在数据量大时有闪烁——1.0 数据量小可接受，后端就绪后换分页。
- 门控图示用纯 flex/字符箭头实现而非 SVG，保证暗色主题与响应式简单可靠。

## Migration Plan

纯前端新增页面，无迁移。占位页被覆写，路由不变。

## Open Questions

无（UI 稿已定稿）。
