# Design: migrate-ts-components

## Context

shadcn ui 组件为 radix-nova 风格（`radix-ui` 统一包、data-slot 属性、cva variants），本地为 JS 版模板。registry 最新 TSX 模板与本地存在行为/样式漂移，直接重生成为不可行方案。

## Goals / Non-Goals

- Goals：44 个组件文件迁移为 ts/tsx；类型完整；**运行时零变化**（class、DOM 结构、导出面、默认值逐字保留）。
- Non-Goals：不升级组件模板样式；不改造组件 API；不处理 pages/router/入口（步骤5）。

## Decisions

### D1：ref-as-prop 而非 forwardRef 泛型

React 19 下函数组件 ref 作为普通 prop 经 `{...props}` 透传，与 `React.forwardRef` 行为等价；采用 `React.ComponentProps<"button">`（含 ref）类型。相比给每个 forwardRef 补双泛型，改动更小、与 shadcn 现行模板一致，后续 CLI 增量更新 diff 最小。

### D2：双轨迁移策略（经漂移比对决定）

以脚本比对 30 对 jsx/tsx 的字符串字面量与导出面：
- 12 个无 class 漂移（alert、badge、breadcrumb、dropdown-menu、empty、input、progress、separator、skeleton、popover、tooltip、select）：采用 shadcn CLI 生成的 TSX（剥除新增的 `"use client"` 指令以与原文件一致），逐文件人工核对逻辑等价。
- 18 个有漂移（avatar、button、calendar、card、chart、checkbox、dialog、field、label、sheet、sidebar、sonner、switch、table、tabs、toggle-group、toggle 等）：以旧 jsx 为行为基准手工转换，仅注入类型。
- 明确拒绝的 registry 变更：sonner 新模板 import `next-themes`（Vite 项目无此依赖，保留本地 theme-provider 方案）；calendar 新模板整体重写且删除 `CalendarDayButton` 导出；dialog/sheet `bg-background`→`bg-popover`；card 间距变量化；button/checkbox/switch/table/tabs/toggle 系列 class 微调。

### D3：类型模式清单

- DOM 元素：`React.ComponentProps<"div"> & { ...自定义 props }`；
- Radix 原语：`React.ComponentProps<typeof DialogPrimitive.Root>`；
- cva：`VariantProps<typeof xxxVariants>`；
- asChild/Slot 组件：`& { asChild?: boolean }`；
- context：`React.createContext<Ctx | null>(null)` + getter 断言非空；
- chart：`ChartConfig` 记录类型 + `keyof` 泛型收窄（沿用本地 chart 的 JS 结构，仅标注）。

## Risks / Trade-offs

- 手工转换量大（约 3400 行 ui + 2000 行业务组件）→ 分批推进、每批跑 typecheck；
- ref-as-prop 移除 forwardRef 属结构性等价变换，React 19 语义一致 → 构建后以 agent-browser 冒烟复核交互组件（dialog/select/tabs）。

## Migration Plan

1. 业务组件 14 个（无 registry 对照，纯手工）；
2. ui 无漂移 12 个（生成文件核对+去 use client）；
3. ui 有漂移 18 个（旧 jsx 手工转换）；
4. 每批 `pnpm typecheck`，最终 lint+build 三绿，agent-browser 冒烟。

## Open Questions

无。
