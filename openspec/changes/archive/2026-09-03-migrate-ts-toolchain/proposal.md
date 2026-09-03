# Proposal: migrate-ts-toolchain

## Why

前端（`web/`）目前全部为 js/jsx（70 文件 / 约 13k 行），零 TS 基础设施：无 `tsconfig.json`（仅 `jsconfig.json`）、无 `typescript` 依赖、ESLint 为纯 JS flat config。要将代码库迁移到 ts/tsx，必须先落地 TS 工具链，使后续变更能在 strict 约束下分批迁移文件，且迁移期间现有 js/jsx 构建与 lint 完全不受影响。

## What Changes

1. 新增 `web/tsconfig.json`：`strict: true` + `allowJs: true`（渐进迁移）+ `checkJs: false` + `noEmit: true` + `jsx: react-jsx` + `moduleResolution: bundler` + `@/*` 路径别名，`include: ["src"]`。
2. 删除 `web/jsconfig.json`：`allowJs` 的 tsconfig 完全接管其路径别名职责，两者并存会让 IDE 选中错误的工程根。
3. `web/package.json` devDependencies 新增 `typescript` 与 `typescript-eslint`。
4. `web/eslint.config.js` 接入 typescript-eslint flat config（recommended 非 type-checked 集）：src glob 扩展为 `*.{js,jsx,ts,tsx}`；`no-unused-vars` 替换为 `@typescript-eslint/no-unused-vars`（保留 `^[A-Z_]` varsIgnorePattern 语义）。
5. `web/package.json` scripts 新增 `"typecheck": "tsc --noEmit"`，作为后续每一步迁移的验收门槛之一。

### Non-Goals

- 不迁移任何 `src/` 文件到 ts/tsx（由后续变更 migrate-ts-api-layer / utils-hooks / components / pages-entry 分批完成）
- 不翻转 `components.json` 的 `"tsx": false`（随组件迁移变更处理）
- 不启用 type-checked lint 规则集（迁移期保持 recommended 轻量集，避免 lint 噪音淹没真实错误）
- 不在 `build` 脚本中串联 typecheck（js 全量在场时无意义，最终清理变更再收紧）

## Impact

- **新增**：`web/tsconfig.json`
- **删除**：`web/jsconfig.json`
- **修改**：`web/eslint.config.js`、`web/package.json`、`web/pnpm-lock.yaml`
- **零改动**：`web/vite.config.js`（`@vitejs/plugin-react` 原生支持 TS 转译）、全部 `src/` 文件
- **风险**：低——纯工具链引入；typescript-eslint 与 ESLint 10 的兼容性以实际安装 + lint 全绿验证
