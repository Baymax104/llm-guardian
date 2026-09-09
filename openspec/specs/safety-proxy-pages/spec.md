# safety-proxy-pages Specification

## Purpose
TBD - created by archiving change feat-safety-proxy-pages. Update Purpose after archive.
## Requirements
### Requirement: 代理管理页列表与状态

`/proxies` 页面 SHALL 以表格展示当前用户的代理：启停 Switch、名称、调用标识（mono+复制）、模型提供商（官方图标或兜底图标+名称）、模型 ID（mono）、绑定规则数 badge、更新时间、操作列（接入信息/规则配置/编辑/删除），SHALL 提供加载骨架与空态文案「还没有代理。创建第一个代理，把上游模型接入守门链路」。

#### Scenario: 列表渲染

- **WHEN** 访问 /proxies 且 mock 层返回 2 条种子代理
- **THEN** 表格渲染两行，主力代理显示启用 Switch、OpenAI 官方图标与名称、gpt-4o mono、规则数 badge 为 3

#### Scenario: 空态

- **WHEN** mock 数据库中代理为空
- **THEN** 页面展示空态插画与文案，不渲染表格

#### Scenario: 未知提供商兜底

- **WHEN** 代理数据包含目录中不存在的 provider key
- **THEN** 提供商列显示 `BlocksIcon` 与该原始 key，不显示破图或错误的内置供应商名称

### Requirement: 代理编辑表单

新建/编辑弹窗 SHALL 包含名称、调用标识、模型提供商、模型 API Key、模型 ID、启停开关；提供商 Select 的每个选项与当前选中值 SHALL 统一显示供应商图标和名称；调用标识 SHALL 按 `^[a-zA-Z0-9_-]{2,64}$` 客户端校验；base_url 输入框 SHALL 始终可编辑——选择内置提供商时预填充其默认地址、切换时整体覆盖，用户可二次修改并校验 URL；编辑时 API Key 留空 SHALL 表示保持不变。

#### Scenario: 内置提供商联动

- **WHEN** 在提供商 Select 中选择带智谱官方图标的「智谱 AI」
- **THEN** Select 收起后仍显示该图标与名称，base_url 输入框预填充 `https://open.bigmodel.cn/api/paas/v4` 且保持可编辑

#### Scenario: 内置地址二次修改

- **WHEN** 选择内置提供商后手动修改 base_url 为其他地址并保存
- **THEN** 校验通过并按修改后的地址保存

#### Scenario: 自定义提供商选项

- **WHEN** 在提供商 Select 中选择「自定义」
- **THEN** 选项和当前选中值均显示固定的 `BlocksIcon`，base_url 为空且可编辑

#### Scenario: 编辑时密钥留空

- **WHEN** 编辑代理且不输入模型 API Key 直接保存
- **THEN** 提交 payload 不含密钥字段，保存成功 toast「已保存」

### Requirement: 接入信息展示

接入信息弹窗 SHALL 展示端点 URL、model 取值（调用标识）、鉴权方式说明与 curl 示例，端点 SHALL 为 `<代理调用 Base URL>/proxy/v1/chat/completions`，其中 Base URL SHALL 取应用标识配置的 `proxy_base_url`（去尾部斜杠），配置为空时 SHALL 回退前端页面 origin；SHALL 提供一键复制。

#### Scenario: 配置了代理调用地址

- **WHEN** 管理员已将 `proxy_base_url` 配置为 `https://api.example.com`，用户打开接入信息弹窗
- **THEN** 端点 URL 与 curl 示例使用 `https://api.example.com/proxy/v1/chat/completions`

#### Scenario: 未配置时回退

- **WHEN** `proxy_base_url` 为空，用户从前端 `https://console.example.com` 打开接入信息弹窗
- **THEN** 端点 URL 使用 `https://console.example.com/proxy/v1/chat/completions`

#### Scenario: curl 复制

- **WHEN** 点击 curl 示例的复制按钮
- **THEN** 剪贴板写入包含该代理调用标识与当前端点 URL 的 curl 命令并 toast「已复制」

### Requirement: 规则绑定抽屉

规则绑定抽屉 SHALL 顶部展示调用方→输入规则→上游模型→输出规则→调用方的门控图示，SHALL 将规则按判定对象分为输入/输出两组 checkbox，停用规则 SHALL 灰显但可选，保存 SHALL 持久化绑定关系。

#### Scenario: 分组展示

- **WHEN** 打开主力代理的绑定抽屉
- **THEN** 输入组含「敏感词拦截」「邮箱泄露检测」「越狱防护」，输出组含「回复长度限制」（停用灰显）

### Requirement: API Key 管理页

`/api-keys` 页面 SHALL 以表格展示名称、掩码 key（mono）、创建时间与删除操作；新建 SHALL 仅填名称；创建成功 SHALL 进入一次性展示态（完整 key+复制+「关闭后无法再次查看」警示，仅确认按钮可关闭）。

#### Scenario: 一次性展示

- **WHEN** 提交新 Key 名称成功
- **THEN** 弹窗展示完整 `lg-` 前缀 key 与警示文案，关闭后列表中新项仅显示掩码

