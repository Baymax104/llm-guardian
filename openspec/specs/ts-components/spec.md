# ts-components Specification

## Purpose
TBD - created by archiving change migrate-ts-components. Update Purpose after archive.
## Requirements
### Requirement: components 层 TS 迁移完成态

`web/src/components/` 下全部组件 SHALL 使用 `.tsx` 后缀，SHALL NOT 存在 `.js/.jsx` 残留。

#### Scenario: 后缀清点

- **WHEN** 检查 `web/src/components/` 目录
- **THEN** 不存在 `.js` / `.jsx` 文件；ui 与业务组件均为 `.tsx`

### Requirement: ref-as-prop 类型模式

ui 组件 SHALL 采用 React 19 ref-as-prop 模式：函数组件 + `React.ComponentProps<"tag">`（或 `React.ComponentProps<typeof XPrimitive>`）props 类型；cva 组件 SHALL 附加 `VariantProps<typeof xxxVariants>`。

#### Scenario: button 组件签名

- **WHEN** 检查 `src/components/ui/button.tsx`
- **THEN** `Button` 为普通函数组件，props 类型含 `React.ComponentProps<"button"> & VariantProps<typeof buttonVariants> & { asChild?: boolean }`，无 `React.forwardRef` 调用

#### Scenario: context 类型收窄

- **WHEN** 检查 `src/components/ui/sidebar.tsx` 的 SidebarContext
- **THEN** `React.createContext<SidebarContextValue | null>(null)`，消费侧经非空断言 helper 收窄

### Requirement: 运行时行为零变化

迁移 SHALL NOT 改变组件的 class 字符串、DOM 结构、导出面与默认值；SHALL NOT 采纳 registry 模板更新带来的样式漂移。

#### Scenario: 关键 class 保留

- **WHEN** 对比迁移前后 `dialog` / `sheet` / `card` / `button` 的 class 字符串
- **THEN** 与迁移前逐字一致（如 dialog 保持 `bg-background`，不引入 `bg-popover`）

#### Scenario: sonner 主题来源不变

- **WHEN** 检查 `src/components/ui/sonner.tsx`
- **THEN** 主题仍读取本地 `@/components/theme-provider`，无 `next-themes` import

#### Scenario: calendar 结构与导出保留

- **WHEN** 检查 `src/components/ui/calendar.tsx`
- **THEN** 保持旧实现结构，`CalendarDayButton` 导出存在

### Requirement: shadcn CLI tsx 配置

`web/components.json` SHALL 配置 `"tsx": true`。

#### Scenario: CLI 新增组件生成 tsx

- **WHEN** 运行 `shadcn add <component>`
- **THEN** 生成 `.tsx` 文件（由 components.json tsx 标志驱动）

### Requirement: 业务组件显式 props 类型

14 个业务通用组件 SHALL 具备显式 props 接口/类型标注。

#### Scenario: 无隐式 any props

- **WHEN** 运行 `pnpm typecheck`
- **THEN** components 层无由缺省 any 引发的报错，全部通过

