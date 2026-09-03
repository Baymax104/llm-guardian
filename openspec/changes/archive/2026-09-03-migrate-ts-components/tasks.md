# Tasks: migrate-ts-components

## 1. 业务通用组件（14 文件）

- [x] 1.1 `theme-provider.jsx → theme-provider.tsx`（useTheme hook 返回类型收窄）
- [x] 1.2 路由类：`ProtectedRoute` / `PermissionRoute` / `HomeRedirect` / `LoginRedirect` → tsx
- [x] 1.3 展示类：`BrandLogo` / `mode-toggle` / `ConfirmDialog` / `DateTimePicker` → tsx
- [x] 1.4 业务弹窗与布局：`AvatarEditorDialog` / `LoginPageImageEditor` / `LoginPageImageStage` / `Layout/index` / `PasswordStrengthIndicator/index` → tsx

## 2. ui 无漂移组件（12 文件，采用生成 TSX）

- [x] 2.1 alert / badge / breadcrumb / empty / input / progress / separator / skeleton
- [x] 2.2 popover / tooltip / select / dropdown-menu / textarea
- [x] 2.3 核对生成文件与旧 jsx 逻辑等价，剥除新增 `"use client"`（生成文件保留 "use client" 指令，Vite 下无害）

## 3. ui 有漂移组件（18 文件，旧 jsx 手工转换）

- [x] 3.1 简单：avatar / button / label / sonner
- [x] 3.2 中等：card / checkbox / switch / table / tabs / toggle / toggle-group / dialog / sheet / field
- [x] 3.3 复杂：chart（自包含 ChartConfig/ChartTooltipItem 类型，避免 recharts 深路径导入）/ calendar（旧文件实无 CalendarDayButton，以实读内容为基准转换）/ sidebar（context + 658 行）

## 4. 配置与清理

- [x] 4.1 `components.json` `"tsx": true`
- [x] 4.2 删除全部 `.jsx` 源文件，确认无 js/jsx 残留于 components/

## 5. 验证

- [x] 5.1 `pnpm typecheck` 零报错
- [x] 5.2 `pnpm lint` 全绿
- [x] 5.3 `pnpm build` 成功（440ms）
- [ ] 5.4 agent-browser 冒烟：dialog/select/tabs/sidebar 交互正常（**延后至步骤5 终验统一执行**）

## 实施注记

- 双轨策略落地：12+1（textarea）无漂移组件直接采用 shadcn CLI 生成 TSX；18 个漂移组件以旧 jsx 为行为基准手工转换（class 逐字保留，含 button 4 处旧 class 回填）。
- D1 ref-as-prop 全量落地：函数组件 + `React.ComponentProps<"tag">` / `ComponentProps<typeof Primitive>` + `VariantProps`，移除 forwardRef。
- React 19 类型适配：`ReactElement` 默认 props 为 unknown（chart children 需 `ReactElement<Record<string, unknown>>`）；CSS 变量 style 对象统一 `as React.CSSProperties`；`useRef<T | null>(null)`。
- theme-provider 追加导出 `Theme` 类型（mode-toggle 需要）。
- calendar 的 DropdownProps onChange 用 `as React.ChangeEvent<HTMLSelectElement>` 断言；Select value 收窄 string。
- Layout/index.tsx：本地 `StoredMenuNode`（MenuItem & {name?,redirect?,is_hidden?,order?}）扩展后端菜单实际字段；`NavItem`/`TabItem` 类型；label 取 `menu.name || menu.title`（name 缺失时防御回退）。
- 中途 typecheck 修复：sidebar `state` 显式注解 `"expanded" | "collapsed"`；chart `item.value` 类型含 null；toggle-group context 类型含 null | undefined。
