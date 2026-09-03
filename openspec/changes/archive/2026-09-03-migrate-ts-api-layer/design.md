# Design: migrate-ts-api-layer

## Context

- 后端统一包裹 `app/schemas/base.py`：`{code, msg, data}`，分页附 `total/page/page_size`（`SuccessExtra`）；成功码 `code === 200 || code === 0`。
- `request.ts` 响应拦截器运行时返回 `response.data`（即业务包裹）而非 AxiosResponse —— axios 默认泛型在调用侧全部「说谎」，这是本层类型化的核心错配。
- 自定义请求标志 `noNeedToken`（跳过注入 Authorization）、`noAuthRefresh`（跳过 401 刷新重试）、`_retry`（重试标记）直接挂在 config 上，TS 下必须模块扩充才能通过 strict。
- 消费矩阵：`api/index.js`（全部端点）、`useAppMeta`/`useErrorHandler` 等 hooks、若干组件直引 `session`/`errorHandler`。

## Goals

- 调用侧获得精确的 `Promise<ApiEnvelope<T>>` 类型
- 拦截器/刷新流程运行时零改动
- DTO 与后端 Pydantic schema 字段名 snake_case 一一对齐（后端未开 camelCase 别名）

## Non-Goals

- codegen、hooks/页面迁移、运行时行为调整

## Decisions

### D1: 包裹与 DTO 类型（src/types/api.ts）

```ts
export interface ApiEnvelope<T = unknown> { code: number; msg: string; data: T }
export interface PaginatedEnvelope<T> extends ApiEnvelope<T[]> {
  total: number; page: number; page_size: number
}
```

DTO 按 `app/schemas/{login,users,roles,apis,system_settings,upload,runtime_config}.py` 与 `navigation.py` 菜单节点对齐：`LoginPayload/JWTOut/UserItem/UserCreatePayload/UserUpdatePayload/RoleItem/ApiItem/ApplicationSettings/LoggingSettings/SecuritySettings/StorageSettings/UploadedFile/OssFile/MenuItem({path,title,icon,children})/UserInfo/PasswordPolicy`。可选字段与后端 `Optional` 对应；时间字段统一 `string`（ISO JSON）。

### D2: axios 模块扩充（request.ts）

```ts
declare module 'axios' {
  export interface AxiosRequestConfig {
    noNeedToken?: boolean
    noAuthRefresh?: boolean
    _retry?: boolean
  }
}
```

拦截器内的 `config.noNeedToken`、`originalRequest._retry` 与 api 层调用点 `{ noNeedToken: true }` 全部获得类型支持。

### D3: http 助手（类型收窄而非包装）

```ts
export const http = {
  get: <T = ApiEnvelope<unknown>>(url: string, config?: AxiosRequestConfig) =>
    request.get(url, config) as Promise<T>,
  post: <T = ApiEnvelope<unknown>>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
    request.post(url, data, config) as Promise<T>,
  delete: <T = ApiEnvelope<unknown>>(url: string, config?: AxiosRequestConfig) =>
    request.delete(url, config) as Promise<T>,
}
```

- 运行时就是原 axios 调用（仅 `as` 断言），不新增包装层。
- blob 下载（`responseType: 'blob'`）拦截器旁路返回完整 response，故该方法保留 `request.get` 并显式 `Promise<AxiosResponse<Blob>>`。

### D4: session.ts

- `getStoredUserInfo(): UserInfo | null`、`getStoredMenus(): MenuItem[]`、`getStoredApiPermissions(): string[]`。
- `JSON.parse` 结果以 `as` 收窄 + try/catch 兜底（保持现状容错语义，不引入运行时校验库）。
- `subscribeSessionChange(listener: () => void): () => void`。

### D5: errorHandler.ts

- `ERROR_TYPES` 用 `as const`，派生 `ErrorType` 联合。
- `StandardError` 接口：`{type, message, code, data, originalError, timestamp}`。
- 入参用最小结构类型 `ErrorLike`（`{response?: {status, data?}}`）而非 any；`extractErrorMessage(response: {data?, status?} | null | undefined, ...)`。
- `GlobalErrorHandler`：`handlers: Map<ErrorType, Handler>`，`handle(error, customHandler?)`。

## Risks / Trade-offs

- **`as` 断言依赖后端契约**：字段名对齐已逐 schema 核对；终验 agent-browser 冒烟覆盖登录/列表链路。
- **js 消费者不受检查**：本变更只保证 ts 侧类型正确，页面迁移时错误消费会逐步暴露——符合渐进策略。

## Migration Plan

单批原子落地；验收 = `pnpm lint` + `pnpm typecheck` + `pnpm build` 三绿；运行时冒烟留待终验变更统一执行。

## Open Questions

无。
