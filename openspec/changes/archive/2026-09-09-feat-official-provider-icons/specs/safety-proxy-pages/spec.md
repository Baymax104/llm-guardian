## MODIFIED Requirements

### Requirement: 代理管理页列表与状态

`/proxies` 页面 SHALL 以表格展示当前用户的代理：启停 Switch、名称、调用标识（mono+复制）、模型提供商（官方图标或兜底图标+名称）、模型 ID（mono）、绑定规则数 badge、更新时间、操作列（接入信息/编辑/删除），SHALL 提供加载骨架与空态文案「还没有代理。创建第一个代理，把上游模型接入守门链路」。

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

新建/编辑弹窗 SHALL 包含名称、调用标识、模型提供商、上游 API Key、模型 ID、启停开关；提供商 Select 的每个选项与当前选中值 SHALL 统一显示供应商图标和名称；调用标识 SHALL 按 `^[a-zA-Z0-9_-]{2,64}$` 客户端校验；内置提供商选中时 base_url 只读自动填充，自定义时可输入并校验 URL；编辑时 API Key 留空 SHALL 表示保持不变。

#### Scenario: 内置提供商联动

- **WHEN** 在提供商 Select 中选择带智谱官方图标的「智谱 GLM」
- **THEN** Select 收起后仍显示该图标与名称，base_url 输入框变为只读且值为 `https://open.bigmodel.cn/api/paas/v4`

#### Scenario: 自定义提供商选项

- **WHEN** 在提供商 Select 中选择「自定义」
- **THEN** 选项和当前选中值均显示固定的 `BlocksIcon`，且 base_url 变为可编辑

#### Scenario: 编辑时密钥留空

- **WHEN** 编辑代理且不输入上游 API Key 直接保存
- **THEN** 提交 payload 不含密钥字段，保存成功 toast「已保存」
