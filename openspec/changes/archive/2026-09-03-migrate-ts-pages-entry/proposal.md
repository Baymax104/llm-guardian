# Proposal: migrate-ts-pages-entry

## Why

前端 TS 迁移已完成工具链（ts-toolchain）、API 层（ts-api-layer）、utils/hooks（ts-utils-hooks）、组件层（ts-components）。剩余最后一批 js/jsx：9 个路由页面、router 装配、App/main 入口链。本变更完成全量迁移并收紧 `allowJs`，使 `web/src` 内不再存在任何 js/jsx 源文件。

## What Changes

- 12 个文件迁移：`pages/` 9 个页面（ApiManagement/AuditLog/Dashboard/ErrorPages/Login/Profile/RoleManagement/SystemSettings/UserManagement）、`router/index.jsx`、`App.jsx`、`main.jsx` → 对应 `.tsx`。
- `index.html` 入口引用 `/src/main.jsx` → `/src/main.tsx`；`main.tsx` 内 `import App from './App.jsx'` 改为 `'./App'`（无扩展名）。
- `tsconfig.json` 收紧：`allowJs: true` → `false`（迁移完成后由 tsc 强制阻断 js/jsx 回流）。
- 页面组件补充显式类型：路由页面默认无 props 或极简 props；状态与回调用 `types/api.ts` 既有 DTO 与步骤 3/4 导出的类型标注。

## Capabilities

### New Capabilities

- `ts-pages-entry`: 页面层、路由装配与入口链的 TypeScript 化及 allowJs 收紧约束。

## Impact

- 影响范围：`web/src/pages/`、`web/src/router/`、`web/src/App.tsx`、`web/src/main.tsx`、`web/index.html`、`web/tsconfig.json`。
- 风险：大型页面（AuditLog 1115 行、SystemSettings 1055 行）手工转换量大，逐文件转换后立即 `pnpm typecheck` 验证；运行时行为零变更（纯类型标注 + 后缀重命名）。
- 验收：三绿（typecheck/lint/build）+ agent-browser 冒烟（登录、核心页面导航）。
