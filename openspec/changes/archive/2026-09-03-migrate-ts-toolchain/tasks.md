# Tasks: migrate-ts-toolchain

> 实施注记：
> - typescript-eslint 8.69 尚不支持 TS 7.0（硬阻断），typescript 钉在 6.x（当前 6.0.3）；TS 7 兼容后可升级。
> - TS 6 下 tsconfig 已无 `baseUrl` 必要（paths 相对 tsconfig 解析），按现代配置省略。
> - 环境修复：pnpm 全局 store 已迁移至 `E:\dev_repo\pnpm\pnpm-store`，重建 node_modules 链接后依赖安装正常。
> - 验证：`pnpm lint` / `pnpm typecheck` / `pnpm build` 三绿。

## 1. 工具链落地

- [x] 1.1 `web/`：`pnpm add -D typescript typescript-eslint`（typescript@6.0.3 + typescript-eslint@8.69.0）
- [x] 1.2 新增 `web/tsconfig.json`（D1 选项集，无 baseUrl）；删除 `web/jsconfig.json`
- [x] 1.3 `web/eslint.config.js`：接入 typescript-eslint recommended；src glob 扩为 `*.{js,jsx,ts,tsx}`；unused 规则切换为 `@typescript-eslint/no-unused-vars`
- [x] 1.4 `web/package.json` scripts 新增 `"typecheck": "tsc --noEmit"`

## 2. 验证

- [x] 2.1 `pnpm lint` 全绿（现存 js/jsx 行为零变化）
- [x] 2.2 `pnpm build` 成功（513ms）
- [x] 2.3 `pnpm typecheck` 零报错（checkJs: false 下 js 不产生类型错误）
