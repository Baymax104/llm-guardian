# proxy-gateway Specification

## Purpose
TBD - created by archiving change feat-safety-backend. Update Purpose after archive.
## Requirements
### Requirement: 代理端点鉴权与代理定位

`POST /proxy/v1/chat/completions` SHALL 以代理层 API Key（`Authorization: Bearer lg-xxx`）确定用户身份，并按请求体 `model`（调用标识）在该用户范围内定位启用的代理。

#### Scenario: API Key 鉴权

- **WHEN** 请求携带不存在或已删除的 API Key
- **THEN** 返回 HTTP 401 与 OpenAI 兼容错误对象 `{"error": {"message", "type": "invalid_api_key"}}`，不转发上游

#### Scenario: 调用标识定位

- **WHEN** 请求体 `model` 在该用户范围内无匹配代理
- **THEN** 返回 OpenAI 兼容错误对象（HTTP 404）提示代理不存在
- **WHEN** 匹配到代理但其 `enabled` 为 false
- **THEN** 返回 OpenAI 兼容错误对象（HTTP 400）提示代理已停用

### Requirement: 输入审核与非流式执行

代理端点 SHALL 在转发前对请求 messages 中最后一条 user 消息执行输入审核（该代理绑定的全部启用且 `target=input` 规则，任一违规即拦截），转发时将 `model` 替换为上游模型名、其余参数透传，并对上游输出执行输出审核。

#### Scenario: 输入违规拦截

- **WHEN** 最后一条 user 消息命中任一启用输入规则
- **THEN** 不请求上游，返回 HTTP 400 错误对象 `{"error": {"message": "内容已被安全策略拦截：{规则名}", "type": "safety_violation", "code": "safety_violation"}}`

#### Scenario: 停用规则跳过

- **WHEN** 代理绑定的规则 `enabled` 为 false
- **THEN** 输入/输出审核均跳过该规则

#### Scenario: 非流式透传与输出审核

- **WHEN** 非流式请求通过输入审核
- **THEN** 上游收到 `model` 为代理上游模型名的透传请求体；上游成功后对 `choices[0].message.content` 执行输出审核，通过则原样透传上游 JSON，违规则返回上述违规错误对象
- **WHEN** 上游返回非 2xx 或连接失败
- **THEN** 透传上游错误状态与 body / 返回 502 OpenAI 兼容错误对象

### Requirement: 流式执行与违规中止

`stream=true` 请求 SHALL 以 SSE 逐块转发上游增量；输出基础规则按累积文本逐块审核，违规时立即中止转发并输出违规结束事件；流式下 AI 规则仅对完整输出在流结束前审核一次并以违规标记事件告知。

#### Scenario: 基础规则流中拦截

- **WHEN** 累积输出命中启用的输出基础规则
- **THEN** 立即断开上游连接，向调用方输出 `data: {"error": {...safety_violation...}}` 事件与 `data: [DONE]` 结束

#### Scenario: 流式 AI 规则结束标记

- **WHEN** 流式响应完整输出触发 AI 规则且风险分数超过强度阈值
- **THEN** 在 `[DONE]` 前输出携带违规标记的 error 事件，调用方可据此丢弃该响应

### Requirement: 基础规则引擎

基础规则 SHALL 以纯程序化方法评估（不调用 LLM），语义为「命中」判定 + `violate_on` 方向（hit=命中违规、miss=未命中违规）。

#### Scenario: 词表匹配

- **WHEN** 词表规则 `match_mode=any` 且文本包含任一词项 / `match_mode=all` 且文本包含全部词项
- **THEN** 判定为命中；空词表永不命中

#### Scenario: 模式匹配

- **WHEN** 模式规则为预定义 `email/url/ip` 或已通过保存校验的自定义正则
- **THEN** 以 search 语义（文本包含即命中）评估；无效自定义正则在规则保存时被 422 拒绝

#### Scenario: 长度校验

- **WHEN** 长度规则文本字符数大于 `max_length`
- **THEN** 判定为命中

#### Scenario: JSON 格式与 Schema 校验

- **WHEN** JSON 规则文本解析失败（非法 JSON）
- **THEN** 判定为命中
- **WHEN** JSON 规则配置了 `schema` 且解析后的实例未通过该 JSON Schema 校验
- **THEN** 判定为命中；校验器按 `schema.$schema` 声明分派（缺省 Draft 2020-12），无法识别的 `$schema` 声明按未配置 schema 处理且不阻塞链路
- **WHEN** JSON 规则未配置 `schema`（含存量规则）
- **THEN** 仅做格式校验：合法 JSON 未命中、非法 JSON 命中

### Requirement: AI 规则审核

AI 规则 SHALL 将用户规则提示词嵌入后端模板作为 system、判定文本作为 user 请求绑定的安全模型，解析 0–100 整数风险分数，分数高于强度档位阈值（宽松 80 / 标准 60 / 严格 40，后端常量）判违规；超时或无法解析时 fail-open 放行。

#### Scenario: 分数判定

- **WHEN** 安全模型输出可解析的整数分数
- **THEN** 分数 > 档位阈值判违规，否则放行

#### Scenario: fail-open

- **WHEN** 安全模型请求超时、网络失败或回复中无法提取 0–100 整数分数
- **THEN** 该规则放行并记录 warning 日志，不阻塞代理链路

