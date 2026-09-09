## Context

前端四个安全页面已按需求 1.0 完成（走 mock 层），其 API 客户端 `web/src/api/index.ts` 已预留全部真实路由路径与请求/响应形状（`MOCK_SAFETY_ENABLED = false` 即切换）。后端已有成熟的分层模式：Tortoise 模型（`BaseModel + TimestampMixin`，`models/__init__.py` 注册）→ `BaseRepository` → 构造注入的 Service → `@inject + Provide[Container.xxx]` 路由 → `Success/SuccessExtra` 信封；业务异常（`ValidationError` 422 / `RecordNotFoundError` 404 / `RecordAlreadyExistsError` 409）由全局 handler 转为 `{code, msg}` 信封，前端 `parseError` 已兼容。菜单由 `app/services/navigation.py` 静态树 + 角色过滤生成。依赖中已有 `httpx 0.28.1`；`pyahocorasick` 需新增。

需求 1.0 四轮澄清已定稿（`docs/需求文档1.0.md`）：实体按用户隔离；AI 规则与安全模型多对一；API Key 唯一确定用户身份；违规即拦截（非流式返回 OpenAI 兼容错误、流式返回违规结束 event）；审核失败 fail-open；输入仅审最后一条 user 消息；风险分数 0–100 整数、阈值宽松 80/标准 60/严格 40（分数**高于**阈值判违规）；代理端点 `/proxy/v1/chat/completions`；1.0 仅支持 OpenAI 兼容上游；不做测试连接、不做审核统计落库。

## Goals / Non-Goals

**Goals:**

- 前端零契约改动切换真实后端（路由、字段、信封、错误码语义与 mock 层完全一致）。
- 完整实现代理执行链路：鉴权 → 定位 → 双向审核 → 透传转发（流式/非流式）。
- 用户级数据隔离（含超级管理员）与密钥安全（上游/模型密钥与 API Key 明文均不回显）。
- 规则引擎纯函数化、可单测；AI 审核 fail-open 不阻塞主链路。

**Non-Goals:**

- 不做审核统计/留痕落库（后续版本）；不做测试连接（下一版本）；不做 JSON Schema 校验（后续版本）；不做非 OpenAI 兼容上游格式。
- 不改动现有系统管理模块、认证体系与既有表结构。
- 不删除前端 mock 层（保留为可回退开发后门）。

## Decisions

### D1：五表模型与用户隔离

新增模型（每个独立文件，注册进 `app/models/__init__.py`，表名小写单数与现有一致）：

- `Proxy`（`proxy`）：`user` FK(User, related_name="proxies")、`name`、`slug`（调用标识）、`provider`、`base_url`、`upstream_api_key`、`upstream_model`、`enabled`；`unique_together ("user", "slug")`。
- `ProxyRule`（`proxy_rule`，显式中间表而非 Tortoise 自动 M2M）：`proxy` FK + `rule` FK；`unique_together ("proxy", "rule")`。显式中间表使绑定替换/级联清理/计数都走普通查询，无需 M2M 管理器语义。
- `ApiKey`（`api_key`）：`user` FK、`name`、`key`（全局唯一索引，`lg-` + 48 hex 小写）、`masked_key`。
- `SafetyRule`（`safety_rule`）：`user` FK、`name`、`rule_type`（CharEnumField）、`target`、`enabled`、`config`（JSONField）；`unique_together ("user", "name")`。
- `SafetyModel`（`safety_model`）：`user` FK、`name`、`provider`、`base_url`、`model`、`api_key`。

所有查询入口（repository list/get/唯一性检查）都以 `user_id` 为第一过滤条件——隔离在数据访问层强制，而非仅在 service 层。枚举加入 `app/models/enums.py`（`SafetyRuleType/RuleTarget` 等，值与前端字符串一致）。

### D2：config 按规则类型判别校验（schema 层）

前端 `config` 是按 `rule_type` 变化的联合形状，但对象内无判别字段，无法用 Pydantic discriminated union。设计：`app/schemas/safety_rules.py` 为五种类型各定义 Config model（`WordListConfig`/`PatternConfig`/`LengthConfig`/`JsonConfig`/`AiConfig`，字段与前端类型一一对应），Create/Update schema 中 `config: dict`；Service 校验时按 `rule_type` 从映射表取对应 Config model `model_validate`，失败抛 `ValidationError`（带首条错误信息）。AI 规则额外校验 `model_id` 属于当前用户。

### D3：规则引擎纯函数

`app/services/rule_engine.py` 不依赖 DB 与网络：

- 词表匹配：`pyahocorasick.Automaton` 每次按词表现建（1.0 词表规模小，无缓存必要）；any=命中任一词项、all=全部命中；空词表视为永不命中。
- 模式匹配：预定义 `email/url/ip` 为模块级编译正则，自定义 `regex` 请求时编译（无效正则在规则保存时即校验，执行期不会再失败）；语义为 `re.search`（文本包含即命中）。
- 长度限制：`len(text) > max_length` 为命中（按字符数）。
- JSON 校验：`json.loads` 抛错为命中。
- `violate_on`：`hit` → 命中即违规；`miss` → 未命中即违规（白名单语义）。
- 对外仅暴露 `evaluate_basic_rule(rule_type, config, text) -> bool`（返回是否违规）。

### D4：AI 审核与 fail-open

`app/services/safety_review_service.py`：

- 模板：后端常量 `SYSTEM_PROMPT_TEMPLATE`，嵌入用户规则提示词，明确要求「仅输出一个 0–100 的整数风险分数，无风险输出 0，不做任何解释」。
- 请求：`httpx.AsyncClient` POST `{base_url}/chat/completions`（`model`、`temperature=0`、system+user 两条 messages），超时 30s（常量）。
- 解析：优先整串转 int；失败则正则提取回复中首个 `0–100` 整数；仍失败 → fail-open 放行并 log warning。网络异常/超时同理 fail-open。
- 阈值：`INTENSITY_THRESHOLDS = {"loose": 80, "standard": 60, "strict": 40}`；**分数 > 阈值**判违规（需求「高于档位阈值」）。

### D5：代理网关执行语义

`app/api/proxy_gateway.py` 独立路由（挂载 `/proxy/v1`，不进 `/api/v1` 管理路由树，openapi 标记 `skip_api_catalog`），编排逻辑放 `app/services/proxy_gateway_service.py`：

- **鉴权**：`Authorization: Bearer lg-xxx` → `ApiKey.key` 精确匹配 → 得到 user；无效返回 OpenAI 兼容错误（HTTP 401，`{"error": {"message", "type": "invalid_api_key"}}`）。
- **定位**：该 user 范围内 `slug == body.model` 且 `enabled` 的代理；未找到/未启用 → 404/400 OpenAI 错误对象。
- **输入审核**：请求体 `messages` 中**最后一条 `role == "user"`** 的 `content`（字符串；非字符串跳过）；执行该代理绑定的全部 `enabled` 且 `target == "input"` 规则；任一违规 → 不转发。违规响应：HTTP 400 + `{"error": {"message": "内容已被安全策略拦截：{规则名}", "type": "safety_violation", "code": "safety_violation"}}`（OpenAI 兼容错误对象形状）。
- **转发**：`httpx` POST `{proxy.base_url}/chat/completions`，`Authorization: Bearer {upstream_api_key}`；请求体除 `model` 替换为 `upstream_model` 外**原样透传**（保留 stream、temperature 等）。
- **非流式输出审核**：上游 2xx 后解析 `choices[0].message.content`，执行 `target == "output"` 规则；违规 → 丢弃上游内容、返回上述违规错误对象；通过 → 原样透传上游 JSON 与 Content-Type。
- **流式输出审核**：`StreamingResponse` 逐 chunk 透传（SSE 原文）；每 chunk 解析 `delta.content` 累积文本并执行 `target == "output"` 的**基础规则**（低成本）；违规 → 断开上游连接、已缓冲未发送内容丢弃，向调用方输出一行 `data: {"error": {...safety_violation...}}` SSE 事件后接 `data: [DONE]` 结束。
- **流式下 AI 规则的权衡**：逐 delta 调用安全模型不可行（每 token 一次 LLM 调用）。1.0 决策：流式场景 AI 规则仅在流结束前对**完整累积文本**审核一次（fail-open），违规则在 `[DONE]` 前输出违规标记 event——调用方可据此丢弃该响应。此限制记录于提案与 spec 场景中，后续版本可改分批审核。
- 上游非 2xx / 网络错误：透传上游状态码与 body（保持 OpenAI 兼容）；连接失败返回 502 OpenAI 错误对象。

### D6：导航菜单与播种

`navigation.py`：`BASE_MENU_TREE` 追加两组（所有登录用户可见，结构/图标与前端 mock 注入完全一致）：

- 「模型代理」`/proxy`（icon `lucide:waypoints`，redirect `/proxies`）→「代理管理」`/proxies`（`lucide:arrow-left-right`）、「API Key」`/api-keys`（`lucide:key-round`）
- 「安全规则」`/safety`（`lucide:shield-check`，redirect `/safety/rules`）→「规则管理」`/safety/rules`（`lucide:scroll-text`）、「安全模型」`/safety/models`（`lucide:bot`）

id 选用 20–22 / 30–32 避开既有 1–15。`DEFAULT_ROLE_MENU_PATHS["普通用户"]` 并入四个叶子路径（新环境）；`sync_default_role_permissions` 增加幂等逻辑：普通用户已有 `menu_paths` 缺安全模块叶子时并入（存量环境升级）。管理员角色默认全部菜单不受影响。

### D7：前端切换

`web/src/mocks/index.ts` 的 `MOCK_SAFETY_ENABLED` 置 `false`。`api/index.ts` 各命名空间的三元分支自动走 `http.*` 真实请求；`getUserMenu` 的 `injectSafetyMenu` 条件注入随之失效（后端菜单已含安全组，且注入函数自带幂等防重）。mock 层与 `resetMockDb` 保留。

## Risks / Trade-offs

- [流式 AI 审核只能在流末标记违规] → 1.0 明确记录该限制；基础规则仍逐增量即时拦截；后续版本可分批审核。
- [SQLite 并发写] → 现有单机场景不变；M2M 替换绑定使用事务（`managed_transaction`）保证一致性。
- [上游请求体透传未知字段] → 需求明确「其余参数透传」；不做白名单过滤，保持 OpenAI 兼容最大透传性。
- [词表每请求重建 Automaton] → 1.0 词表规模小，性能可接受；缓存留待后续版本。
- [pyahocorasick 新增二进制依赖] → Windows/Linux 均有预编译 wheel，风险低。

## Migration Plan

1. `uv add pyahocorasick`；新增模型与枚举 → `aerich` 生成迁移并提交。
2. 实现 repositories / schemas / services（含规则引擎、AI 审核）+ 单测。
3. 实现 API 路由 + 容器/挂载注册 + 菜单与播种增强；`db upgrade` + bootstrap 实测。
4. 前端开关切换；lint/build；起服务 playwright 真实链路冒烟（登录 → 菜单 → 四页 CRUD → 代理端点违规拦截）。
5. OpenAPI 导出质量门禁 + Apifox 导入同步。
6. 回退路径：前端开关置回 `true` 即回 mock；后端新表独立、不影响既有功能。

## Open Questions

无阻塞性问题。阈值常量（80/60/40）与 AI 审核超时（30s）按需求与设计定稿取值，如需调整仅改后端常量。
