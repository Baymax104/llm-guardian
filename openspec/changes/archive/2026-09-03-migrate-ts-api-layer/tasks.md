# Tasks: migrate-ts-api-layer

> 实施注记：
> - `api/index.ts` 的 login/refreshToken 也走 `http.post`（原 request.post 直调的返回类型是 AxiosResponse，与实际解包行为不符）。
> - `errorHandler.ts` 以结构化 `ResponseLike`/`ErrorLike` 最小类型替代 any；`data.code` 经 `as number` 收窄（运行时语义不变）。
> - `session.ts` 的 `subscribeSessionChange` 返回类型显式化为 `SessionListener`（`() => void` 解绑函数）。
> - 验证：lint / typecheck / build 三绿；拦截器逐行对照无逻辑增删。

## 1. 类型基建

- [x] 1.1 新增 `web/src/types/api.ts`：`ApiEnvelope`/`PaginatedEnvelope` + 全量 DTO（登录/JWT/用户/角色/API/四类设置/上传/菜单/用户信息/密码策略/审计日志/平台概览）
- [x] 1.2 `request.js → request.ts`：axios 模块扩充（`noNeedToken`/`noAuthRefresh`/`_retry`）+ `http.get/post/delete` 泛型助手；拦截器逐行平移
- [x] 1.3 `api/index.js → api/index.ts`：全部命名空间方法改用 `http.*` + 泛型标注；blob 下载显式 `AxiosResponse<Blob>`
- [x] 1.4 `session.js → session.ts`：导出函数类型化（UserInfo/MenuItem[]/string[]）
- [x] 1.5 `errorHandler.js → errorHandler.ts`：`as const` ERROR_TYPES + `StandardError` + `GlobalErrorHandler` 泛型化

## 2. 验证

- [x] 2.1 `pnpm lint` 全绿
- [x] 2.2 `pnpm typecheck` 零报错（strict 下 ts 文件全量检查）
- [x] 2.3 `pnpm build` 成功（449ms）
- [x] 2.4 代码审查：拦截器/刷新流程与原 js 逐行等价（无逻辑增删）
