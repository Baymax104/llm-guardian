## Why

前端安全模块（模型代理、API Key、安全规则、安全模型四个页面）目前完全运行在本地 mock 层（`MOCK_SAFETY_ENABLED = true`，localStorage 持久化），无法多端共享数据、无法被真实调用方使用。需求 1.0 的核心是「大模型安全代理平台」：代理真实的 LLM API 调用并在链路上应用安全规则——这必须由后端承载。现需实现支撑需求 1.0 的全部后端功能：实体存储、管理接口、代理执行端点、规则引擎与 AI 审核。

## What Changes

- 新增 5 张数据表（均含 `user_id` 外键实现用户级隔离，超级管理员亦不可跨用户访问）：`proxy`（代理配置，调用标识用户内唯一）、`proxy_rule`（代理-规则多对多绑定）、`api_key`（用户级调用密钥，明文仅创建时返回一次）、`safety_rule`（规则配置，`config` JSON 按五种规则类型判别校验）、`safety_model`（AI 审核用 OpenAI 兼容模型配置）；生成并提交对应 Aerich 迁移。
- 新增四组管理 API（沿用现有路由/容器/仓储模式，JWT 认证 + 用户隔离，响应对齐前端已预留的路由与信封契约）：
  - `/proxies`：列表（含绑定规则数）/创建/更新（上游密钥留空=不变、永不回显）/启停/删除（级联清理绑定）/绑定读取与保存；
  - `/api_keys`：列表（仅掩码）/创建（一次性返回明文）/删除；
  - `/safety_rules`：列表（含被代理引用数）/创建/更新/启停/删除（从所有代理绑定中移除）；
  - `/safety_models`：列表（含被 AI 规则引用数）/创建/更新（密钥留空=不变）/删除（被引用时 409 拦截）。
- 新增代理执行端点 `POST /proxy/v1/chat/completions`（OpenAI 兼容）：API Key 鉴权确定用户身份 → 按请求体 `model`（调用标识）在该用户范围内定位启用代理 → 输入审核（最后一条 user 消息）→ 转发上游（`model` 替换为上游模型名，其余参数透传）→ 输出审核 → 返回调用方；非流式违规返回 OpenAI 兼容错误对象，流式违规立即中止转发并输出携带违规标记的结束 event。
- 新增基础规则引擎（词表匹配 `pyahocorasick` any/all、模式匹配 预定义 email/url/ip + 自定义正则 search、长度限制按字符数、JSON 校验；支持命中/未命中双向违规判定）与 AI 规则审核（用户提示词嵌入后端模板作为 system、判定文本作为 user、请求安全模型、解析 0–100 风险分数、宽松/标准/严格三档阈值 80/60/40、超时或解析失败 fail-open 放行）。
- 后端导航注入「模型代理」（代理管理、API Key）与「安全规则」（规则管理、安全模型）两个一级菜单组（所有登录用户可见），普通用户默认角色菜单路径同步并入；bootstrap 幂等补齐已有环境的普通用户菜单。
- 前端切换真实后端：`MOCK_SAFETY_ENABLED` 置 `false`（mock 层代码保留作为开发后门，可随时回退）；菜单改由后端 `/base/usermenu` 返回。

## Capabilities

### New Capabilities

- `safety-backend`: 安全模块数据模型（用户隔离、密钥不回显契约）与四组管理 CRUD 接口。
- `proxy-gateway`: 代理执行端点、基础规则引擎与 AI 规则审核的执行语义。

### Modified Capabilities

- `safety-frontend-foundation`: 模拟数据层默认关闭，安全模块数据请求与菜单改由真实后端承载（mock 层保留为可回退的开发后门）。

## Impact

- 后端新增：`app/models/`（5 个模型文件 + enums 扩展）、`app/repositories/`（4 个）、`app/services/`（4 个管理服务 + 规则引擎 + AI 审核 + 网关编排）、`app/schemas/`（安全模块 schema）、`app/api/v1/`（4 组路由）+ `app/api/proxy_gateway.py`（独立挂载 `/proxy/v1`）、`app/core/container.py`、`app/core/init_app.py`、`app/services/navigation.py`、`app/bootstrap/seeding.py`（普通用户菜单幂等并入）。
- 数据库：新增 5 表迁移（`uv run python -m app db upgrade` / bootstrap 自动应用）；无既有表结构变更。
- 依赖：新增 `pyahocorasick`（词表匹配，需求指定）；上游转发与 AI 审核复用已有 `httpx`。
- 前端：`web/src/mocks/index.ts` 开关置 false；菜单注入逻辑随开关自动失效（保留三元分支）。
- 验证：pytest 单测（规则引擎/AI 审核解析/各服务唯一性与隔离语义）、`db upgrade` 实测、OpenAPI 导出 + Apifox 同步、起服务后 playwright 真实链路冒烟。
