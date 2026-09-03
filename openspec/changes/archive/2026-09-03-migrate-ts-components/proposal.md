# Proposal: migrate-ts-components

## Why

前端 TS 迁移的第四步。工具链（ts-toolchain）、API 层（ts-api-layer）、utils/hooks（ts-utils-hooks）已完成迁移；剩余 `src/components/` 下 44 个 js/jsx 文件（30 个 shadcn ui 组件 + 14 个业务通用组件）是最大的未迁移区块。本步骤将其迁移为 ts/tsx，使 components 层获得完整类型标注，并为步骤5（pages/router/入口迁移）扫清依赖。

## What Changes

- `src/components/ui/*.jsx`（30 个）→ `.tsx`：
  - 统一采用 React 19 ref-as-prop 模式（`React.ComponentProps<"tag">` + `VariantProps`），移除 `React.forwardRef` 包装；
  - context（sidebar）、cva variants（button/badge/toggle/toggle-group/tabs/alert）、chart 泛型容器等补齐类型；
  - **运行时行为与样式零变化**：以现有 jsx 为唯一行为基准，class 字符串逐字保留；不引入 registry 模板更新（经比对 registry 最新模板与本地存在 class 漂移，如 dialog `bg-background`→`bg-popover`、calendar 整体重写，均不采纳）。
- `src/components/*.jsx`（14 个业务组件：AvatarEditorDialog、BrandLogo、ConfirmDialog、DateTimePicker、HomeRedirect、Layout、LoginPageImageEditor、LoginPageImageStage、LoginRedirect、mode-toggle、PasswordStrengthIndicator、PermissionRoute、ProtectedRoute、theme-provider）→ `.tsx`：纯类型标注，props 接口显式化。
- `components.json` 翻转 `"tsx": true`（shadcn CLI 后续新增组件直接生成 tsx）。
- 原 `.js/.jsx` 文件删除，import 路径无扩展名不受影响。

## Capabilities

### 新增 capability：ts-components

规范 components 层 TS 迁移完成态：文件后缀、类型模式（ref-as-prop / ComponentProps / VariantProps / context 泛型）、行为零变化约束、shadcn CLI tsx 配置。

## Impact

- 代码：`web/src/components/**`（44 文件重命名+类型化）、`web/components.json`。
- 依赖：无新增（类型来自 react/radix-ui/cva/recharts 既有包）。
- 风险：ui 组件数量多、compound 组件密集；通过「旧 jsx 为行为基准 + 三绿验证 + 冒烟」控制。calendar/sonner 与 registry 最新模板结构差异大，必须手工转换（sonner 新模板依赖 next-themes，不适用于 Vite）。
