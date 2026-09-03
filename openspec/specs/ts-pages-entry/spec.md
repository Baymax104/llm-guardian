# ts-pages-entry Specification

## Purpose
TBD - created by archiving change migrate-ts-pages-entry. Update Purpose after archive.
## Requirements
### Requirement: 页面层 TypeScript 化

`web/src/pages/` 下 SHALL NOT 存在 `.js`/`.jsx` 文件；全部页面 SHALL 为 `.tsx` 且通过 `tsc --noEmit` 检查。

#### Scenario: pages 目录无 js/jsx 残留

- **WHEN** 枚举 `web/src/pages/` 下全部文件
- **THEN** 不存在 `.js` 或 `.jsx` 后缀的文件，且 `pnpm typecheck` 无错误

#### Scenario: 页面消费既有类型资产

- **WHEN** 检查页面内的列表状态与请求调用
- **THEN** 实体数组使用 `types/api.ts` 的 DTO（如 `AuditLogItem[]`、`UserInfo[]`），不重复定义同名形状的本地接口

### Requirement: 入口链全 TS

入口链 `index.html → main.tsx → App.tsx → router/index.tsx → pages` SHALL 全部为 TypeScript，模块内组件 import SHALL NOT 携带 `.jsx`/`.js` 扩展名。

#### Scenario: index.html 指向 TS 入口

- **WHEN** 检查 `web/index.html` 的 module script 引用
- **THEN** 引用为 `/src/main.tsx`

#### Scenario: main 模块无扩展名 import

- **WHEN** 检查 `web/src/main.tsx` 的 App 导入
- **THEN** import 说明符不带文件扩展名，且 `pnpm build` 成功产出

### Requirement: allowJs 收紧

迁移完成后 `web/tsconfig.json` 的 `compilerOptions.allowJs` SHALL 为 `false`，使 `src` 内任何 js/jsx 回流直接导致 typecheck 失败。

#### Scenario: 关闭 allowJs 后三绿

- **WHEN** `allowJs` 为 `false` 时运行 `pnpm typecheck` 与 `pnpm build`
- **THEN** 两者均成功，证明 src 内已无被依赖的 js/jsx 文件

### Requirement: 运行时行为零变更

本迁移 SHALL NOT 改变任何页面的运行时逻辑、路由路径、请求行为与 UI 表现。

#### Scenario: 冒烟验证核心链路

- **WHEN** 启动后端（9999）与前端 dev server，以管理员登录后依次访问 Dashboard、用户管理、角色管理、API 管理、审计日志、系统设置、Profile
- **THEN** 各页面正常渲染，浏览器控制台无错误，登录/登出流程正常

