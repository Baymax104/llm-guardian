# Design: migrate-ts-toolchain

## Context

- 构建链：Vite 8 + `@vitejs/plugin-react`，TS/TSX 转译由 esbuild 原生处理，**不做类型检查** → 类型检查必须由独立 `tsc --noEmit` 承担。
- Lint 链：ESLint 10 flat config（`defineConfig`），现有 `src/**/*.{js,jsx}` 规则集 + react-hooks/react-refresh 插件。
- `@types/react` / `@types/react-dom` 已在 devDependencies（19.x）。
- 迁移策略（总纲）：渐进式分批迁移，`allowJs: true` 保证 js/ts 混编期 Vite 与 tsc 均无摩擦；strict 自始开启，倒逼每个转换文件即达严格标准。

## Goals

- TS 编译配置就位：strict、路径别名、noEmit、bundler 解析
- ESLint 对 ts/tsx 生效且对现存 js/jsx 行为零变化
- `pnpm typecheck` 作为每批迁移的机器验收门槛

## Non-Goals

- 文件迁移本身；components.json 翻转；type-checked lint；build 串联 typecheck

## Decisions

### D1: tsconfig 选项

```jsonc
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "strict": true,
    "noEmit": true,
    "allowJs": true,
    "checkJs": false,
    "skipLibCheck": true,
    "isolatedModules": true,
    "useDefineForClassFields": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "baseUrl": ".",
    "paths": { "@/*": ["./src/*"] }
  },
  "include": ["src"]
}
```

- `moduleResolution: bundler`：与 Vite 的裸导入解析一致，无需 `.js` 扩展后缀。
- `allowJs + checkJs: false`：js 文件仅参与解析（保证 import 图完整），不产生类型报错——渐进迁移的关键开关。
- `noUnusedLocals/noUnusedParameters`：与 lint 的 unused 规则形成双保险，TS 侧更严格（区分 locals/params）。
- `vite.config.js` 不纳入 include：保持纯前端 src 工程，Node 侧配置由 ESLint node globals 覆盖。

### D2: typescript-eslint 接入形态

- 采用 `tseslint.configs.recommended`（非 type-checked）：无 `parserOptions.project` 负担，lint 速度与迁移期体验优先；类型级规则交给 `tsc --noEmit`。
- `no-unused-vars` → `@typescript-eslint/no-unused-vars`，保留 `varsIgnorePattern: '^[A-Z_]'`（现有代码以大写/下划线开头标识「有意忽略」，如 catch `_error`）。
- react-hooks / react-refresh 规则对 ts/tsx 同样适用，glob 统一扩为 `src/**/*.{js,jsx,ts,tsx}`。

### D3: jsconfig.json 删除时机

tsconfig `allowJs: true` 后，jsconfig 的存在会让 IDE 在两个 project root 间歧义（VSCode 优先 tsconfig）。本变更即删，路径别名由 tsconfig `paths` 完整承接。

### D4: typecheck 脚本

`"typecheck": "tsc --noEmit"` 独立脚本，不串联进 build（js 全量在场时类型检查覆盖不完整，串联无意义）；最终清理变更（pages-entry）在 js 清零后评估串联。

## Risks / Trade-offs

- **typescript-eslint × ESLint 10 兼容**：以安装后 `pnpm lint` 全绿为准；若 peer 冲突则降级 ESLint 至 9.x（build/lint 均无 10 独占特性依赖）。
- **strict 首日即开**：转换批次必须完整达标才能过 typecheck——接受，这是迁移质量门槛。

## Migration Plan

单批原子落地；验收 = `pnpm lint` + `pnpm build` + `pnpm typecheck` 三绿（当前全 js，typecheck 应零报错通过）。

## Open Questions

无。
