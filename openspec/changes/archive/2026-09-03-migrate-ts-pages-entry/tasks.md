# Tasks: migrate-ts-pages-entry

## 5.1 提案与规范

- [x] 创建变更四件套并通过 `openspec validate migrate-ts-pages-entry`
  - 注：openspec CLI 需在仓库根运行。

## 5.2 入口链与小文件批

- [x] `main.jsx → main.tsx`（App import 去扩展名）；`index.html` 入口改 `/src/main.tsx`
  - 注：`document.getElementById('root')!` 非空断言。
- [x] `App.jsx → App.tsx`
  - 注：ToasterPosition 经 `ComponentProps<typeof Toaster>['position']` 推导。
- [x] `router/index.jsx → router/index.tsx`（路由表类型化）
  - 注：`withSuspense = (node: ReactNode)`。
- [x] `pages/ErrorPages/index.jsx → .tsx`
  - 注：ErrorPageConfig.icon 用 LucideIcon。

## 5.3 页面批次迁移

- [x] `Login`（246 行，含登录页图片编辑器联动）
- [x] `Dashboard`（644 行，OverviewData 消费）
  - 注：Overview 类型对齐 OverviewService 实际产出（OverviewTrendItem/OverviewChartItem/OverviewActivity 收紧入 types/api）。
- [x] `ApiManagement`（528 行）
  - 注：getTags 返回 ApiTagOption[]（后端 {label,value,count}）。
- [x] `RoleManagement`（681 行）
  - 注：新增 RoleListItem/RoleMenuNode/RoleApiGroup/RolePermissionOptions；users.resetPassword 参数修正为 {user_id,new_password}。
- [x] `UserManagement`（869 行）
- [x] `Profile`（668 行）
- [x] `AuditLog`（1115 行）
  - 注：游标分页，PaginatedEnvelope 增可选 has_more/next_cursor（向后兼容）。
- [x] `SystemSettings`（1055 行）
  - 注：四 Tab 表单（应用/日志/安全/存储）；saveApplicationSettings 走 FormData。

## 5.4 收紧与验证

- [x] 删除全部剩余 `.js/.jsx`，确认 `web/src` 无 js/jsx 残留
  - 注：fd -e js -e jsx src/ 无输出。
- [x] `tsconfig.json` 翻转 `allowJs: false`
- [x] 三绿：`pnpm typecheck` / `pnpm lint` / `pnpm build`
  - 注：typecheck 0 错 / lint 0 错 / build 922ms。
- [x] agent-browser 冒烟：后端 9999 + 前端 dev，登录 admin，访问 Dashboard/用户/角色/API/审计/设置/Profile 页无控制台错误
  - 注：登录→Dashboard（图表/最近活动）→/system/users→/system/roles→/system/apis→/system/audit→/system/settings（4 Tab）→/profile（表单回填）全通过，console 无 error 级日志；验证后已终止前后端进程树并确认端口释放。
