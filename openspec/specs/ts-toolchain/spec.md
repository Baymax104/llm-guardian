# ts-toolchain Specification

## Purpose
TBD - created by archiving change migrate-ts-toolchain. Update Purpose after archive.
## Requirements
### Requirement: TS 编译配置

`web/tsconfig.json` SHALL 以 `strict: true`、`allowJs: true`、`checkJs: false`、`noEmit: true`、`jsx: react-jsx`、`moduleResolution: bundler` 配置，SHALL 声明 `@/* → ./src/*` 路径别名，SHALL 仅 include `src`；`web/jsconfig.json` SHALL NOT 存在。

#### Scenario: 渐进混编不阻断

- **WHEN** `src/` 同时存在 js/jsx 与 ts/tsx 文件并互相 import
- **THEN** `pnpm typecheck`（`tsc --noEmit`）不因 js 文件本身产生类型错误（checkJs 关闭），ts/tsx 文件受 strict 全量检查

#### Scenario: 路径别名类型解析

- **WHEN** ts 文件 `import { cn } from '@/lib/utils'`
- **THEN** tsc 经 `paths` 配置解析成功，无需相对路径

### Requirement: ESLint 支持 TS

`web/eslint.config.js` SHALL 通过 typescript-eslint（recommended 非 type-checked 集）覆盖 `src/**/*.{js,jsx,ts,tsx}`，unused 检查 SHALL 使用 `@typescript-eslint/no-unused-vars` 且保留 `varsIgnorePattern: '^[A-Z_]'` 语义。

#### Scenario: ts/tsx 文件可被 lint

- **WHEN** 运行 `pnpm lint` 且 src 含 ts/tsx 文件
- **THEN** 无 parser 错误，TS 规则集生效

#### Scenario: js 规则语义保持

- **WHEN** 检查现存 js/jsx 的 lint 输出
- **THEN** 与接入前行为一致（recommended 集不引入迁移期噪音）

### Requirement: 类型检查脚本

`web/package.json` scripts SHALL 提供 `typecheck`（`tsc --noEmit`），作为每批迁移的验收门槛。

#### Scenario: 脚本可执行

- **WHEN** 在 `web/` 运行 `pnpm typecheck`
- **THEN** 命令存在且以退出码反映类型检查结果

