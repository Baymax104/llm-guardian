# ts-api-layer Specification

## Purpose
TBD - created by archiving change migrate-ts-api-layer. Update Purpose after archive.
## Requirements
### Requirement: 业务包裹与 DTO 类型

`web/src/types/api.ts` SHALL 定义 `ApiEnvelope<T>`（`{code, msg, data}`）与 `PaginatedEnvelope<T>`（附 `total/page/page_size`），SHALL 提供与后端 Pydantic schema 字段名对齐的 DTO 集合。

#### Scenario: 包裹结构

- **WHEN** 检查 `ApiEnvelope` 定义
- **THEN** 字段为 `code: number`、`msg: string`、`data: T`，与 `app/schemas/base.py` 的 `BaseResponse` 内容一致

#### Scenario: 分页端点类型

- **WHEN** api 层标注 `http.get<PaginatedEnvelope<UserItem>>('/user/list')`
- **THEN** 调用侧 `response.data` 为 `UserItem[]`、`response.total` 为 `number`

### Requirement: 请求层类型化且运行时零改动

`web/src/utils/request.ts` SHALL 通过 `declare module 'axios'` 扩充自定义请求标志类型，SHALL 导出 `http.get/post/delete` 泛型助手（仅类型收窄），拦截器逻辑 SHALL 与原 js 实现逐行等价。

#### Scenario: 自定义标志类型化

- **WHEN** 调用 `request.post(url, data, { noNeedToken: true, noAuthRefresh: true })`
- **THEN** tsc 接受该配置对象（模块扩充生效）

#### Scenario: 刷新与解包行为不变

- **WHEN** 审查 request.ts 拦截器
- **THEN** token 刷新单飞、401 重试、业务错误 reject、blob 旁路逻辑与迁移前一致

### Requirement: API 客户端类型化

`web/src/api/index.ts` SHALL 保持命名空间结构与方法名不变，SHALL 为每个方法标注载荷与响应泛型。

#### Scenario: 方法签名

- **WHEN** 检查 `api.auth.login`
- **THEN** 签名为 `(data: LoginPayload) => Promise<ApiEnvelope<JWTOut>>` 一类的完整类型

#### Scenario: js 消费者不受影响

- **WHEN** 仍为 js 的 hooks/页面 import `@/api`
- **THEN** 运行时行为不变（扩展名无关解析）

### Requirement: 会话与错误工具类型化

`web/src/utils/session.ts` SHALL 返回精确类型（`UserInfo | null`、`MenuItem[]`、`string[]`），`web/src/utils/errorHandler.ts` SHALL 以 `StandardError` 接口与 `ErrorType` 联合类型暴露 API。

#### Scenario: session 返回类型

- **WHEN** 调用 `getStoredUserInfo()`
- **THEN** 返回类型为 `UserInfo | null`

#### Scenario: 错误类型联合

- **WHEN** 引用 `ERROR_TYPES`
- **THEN** 值为字面量联合（`as const`），`createStandardError` 返回 `StandardError`

