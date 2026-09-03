# Proposal: migrate-ts-api-layer

## Why

API/请求层是前端类型化的根基：所有页面与 hooks 的数据都流经 `request.js`（axios 实例 + 拦截器）与 `api/index.js`（无类型嵌套命名空间）。先类型化此层，后续组件/页面迁移即可直接消费精确的 DTO 类型，而不是在页面里重复手写。该层也是最需要小心运行时零改动的部分（token 刷新、业务错误解包、blob 旁路均在此实现）。

## What Changes

1. 新增 `web/src/types/api.ts`：业务包裹 `ApiEnvelope<T>`（`{code, msg, data}`）与分页包裹 `PaginatedEnvelope<T>`（附 `total/page/page_size`），以及从后端 Pydantic schema 对齐提取的 DTO（登录/JWT、用户、角色、API 元数据、四类系统设置、上传文件、菜单节点、用户信息、密码策略等）。
2. `web/src/utils/request.js` → `request.ts`：
   - `declare module 'axios'` 模块扩充，为 `AxiosRequestConfig` 增加自定义标志 `noNeedToken` / `noAuthRefresh` / `_retry`；
   - 导出 `http.get/post/delete` 泛型助手（拦截器运行时已解包为业务包裹，助手仅做返回类型收窄，零运行时改动）；
   - 拦截器逻辑逐行平移，行为不变。
3. `web/src/api/index.js` → `api/index.ts`：全部命名空间方法改用 `http.*` 助手并标注载荷/响应泛型；blob 下载保留 `request.get` 并显式标注 `AxiosResponse<Blob>`。
4. `web/src/utils/session.js` → `session.ts`：导出函数补全参数/返回类型（`UserInfo | null`、`MenuItem[]`、`string[]` 等），`JSON.parse` 经 try/catch 收窄。
5. `web/src/utils/errorHandler.js` → `errorHandler.ts`：`ERROR_TYPES` 转 `as const` 联合类型，标准化错误对象为 `StandardError` 接口，`GlobalErrorHandler` 泛型化；结构化的 `ErrorLike` 最小类型替代裸 any。

### Non-Goals

- 不迁移 hooks/组件/页面（后续变更）
- 不引入 OpenAPI codegen 依赖（手写前端实际消费的 DTO 子集，规模可控且可读）
- 不改动后端任何代码
- 不改任何运行时行为（token 刷新、错误解包、重定向逻辑逐行平移）

## Impact

- **新增**：`web/src/types/api.ts`
- **重命名+重写**：`web/src/utils/request.js→.ts`、`web/src/api/index.js→.ts`、`web/src/utils/session.js→.ts`、`web/src/utils/errorHandler.js→.ts`
- **零改动**：全部消费者（hooks/组件/页面仍为 js，扩展名无关导入不受影响）；后端
- **风险**：中——拦截器与刷新流程是认证命脉；以逐行平移 + 三绿 + 终验 agent-browser 登录冒烟兜底
