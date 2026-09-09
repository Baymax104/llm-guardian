## MODIFIED Requirements

### Requirement: 模拟数据层

前端 SHALL 内置 mock 数据层作为可回退的开发后门（localStorage 持久化），默认关闭（`MOCK_SAFETY_ENABLED = false`），安全模块数据请求由真实后端承载。

#### Scenario: 总开关默认真实后端

- **WHEN** 检查 `web/src/mocks/index.ts`
- **THEN** `MOCK_SAFETY_ENABLED` 为 `false`，四个安全命名空间请求 `/api` 真实后端；置回 `true` 可恢复 mock 层（种子播种、localStorage 持久化、200–400ms 模拟延迟、业务失败模拟语义不变）

#### Scenario: 真实后端数据契约

- **WHEN** mock 关闭后操作四个安全页面
- **THEN** 列表/创建/更新/删除/启停/绑定与 API Key 明文一次性展示行为不变，错误提示（409 调用标识/规则名冲突、409 安全模型被引用、422 校验）文案与 mock 阶段一致

### Requirement: 导航注入与路由占位

安全模块导航 SHALL 由后端菜单下发（「模型代理」「安全规则」分组），前端不再注入；四个路由页面保持可达。

#### Scenario: 后端菜单下发

- **WHEN** 登录成功后检查侧边栏（mock 关闭状态）
- **THEN** 顺序为 工作台 → 模型代理（代理管理、API Key）→ 安全规则（规则管理、安全模型）→ 系统管理，分组与图标由 `/base/usermenu` 响应提供

#### Scenario: 路由占位可达

- **WHEN** 分别访问 `/proxies` `/api-keys` `/safety/rules` `/safety/models`
- **THEN** 均渲染对应页面（登录态下），不出现 404
