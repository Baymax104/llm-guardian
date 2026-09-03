# Design: migrate-ts-pages-entry

## Context

步骤 1-4 已建立完整类型资产：`types/api.ts`（全量 DTO）、`utils/request.ts`（http 泛型助手）、`api/index.ts`（命名空间方法签名）、`utils/*.ts` 与 `hooks/*.ts`（业务工具类型）、`components/**/*.tsx`（44 文件）。页面层是唯一剩余的 js/jsx 消费方。

## Goals / Non-Goals

- Goals: 12 文件 TS 化；入口链（index.html → main → App → router → pages）全 TS；`allowJs` 收紧为 false。
- Non-Goals: 不改任何运行时逻辑、样式、请求行为；不重构页面内部结构；不新增依赖。

## Decisions

### D1: 页面组件 props 形态

路由页面由 React Router 直接挂载，绝大多数无 props。统一写法：

- 无 props：`function PageName()` 直接 default export，不引入 `React.Props` 之类的空类型。
- 少数内部props（如 ErrorPages 的 `NotFound`/`Forbidden` 若接受 title 等）：显式 interface。

状态与数据用既有类型：列表页状态 `UserInfo[]`/`RoleItem[]`/`ApiItem[]`/`AuditLogItem[]`；分页响应 `PaginatedEnvelope<T>`；表单 payload 用 `UserCreatePayload` 等；`useSearchParams`/`useNavigate` 由 react-router 自带类型推断。

### D2: 转换顺序与验证节奏

小文件先行建立模式（main → App → router → ErrorPages → Login），再按 Dashboard → ApiManagement → RoleManagement → UserManagement → Profile → AuditLog → SystemSettings（大文件压轴）。每完成一批跑一次 `pnpm typecheck`，全部完成后三绿。

### D3: allowJs 收紧时机

`allowJs: false` 在最后一个 js/jsx 删除后立即翻转，早于最终三绿验证，使 tsc 成为「无 js/jsx 残留」的机械保证（include 只含 src，任何回流文件会被 `TS Nah` 类型检查直接拒绝编译）。

### D4: 入口链同步

`index.html` 的 `/src/main.jsx` 是 Vite 构建入口硬编码，必须与 `main.tsx` 重命名同一次变更同步修改；`main.tsx` 内对 App 的 import 改为无扩展名（全仓库唯一带扩展名的组件 import）。

## Risks / Trade-offs

- 大文件手工转换的遗漏风险：以旧 jsx 为行为基准逐段平移，只加类型不改逻辑；typecheck + build 双重兜底。
- `noUnusedLocals`/`noUnusedParameters` 在旧 js 中存在未使用变量时会报错：转换时清理（属类型层清理，不影响运行时）。

## Migration Plan

1. 小文件批：main/App/router/ErrorPages → typecheck。
2. 中文件批：Login/Dashboard/ApiManagement → typecheck。
3. 大文件批：RoleManagement/UserManagement/Profile → typecheck。
4. 压轴批：AuditLog/SystemSettings → typecheck。
5. 删除全部旧 js/jsx → `allowJs` 翻 false → 三绿 → agent-browser 冒烟。
