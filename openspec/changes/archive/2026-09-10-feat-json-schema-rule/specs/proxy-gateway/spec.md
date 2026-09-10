## MODIFIED Requirements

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
