## MODIFIED Requirements

### Requirement: 安全模型管理页

`/safety/models` 页面 SHALL 以表格展示：名称、提供商（官方图标或兜底图标+名称）、模型 ID（mono）、被引用 N 条、创建时间、操作（编辑/删除）；编辑弹窗 SHALL 含名称/提供商（选项与当前选中值均显示相同图标和名称，内置联动只读 base_url，自定义可输入）/Base URL/API Key（编辑留空=不变）/模型 ID；删除被 AI 规则引用的模型 SHALL 展示 409 文案 toast（「该安全模型仍被 N 条 AI 规则使用」）。

#### Scenario: 提供商视觉一致

- **WHEN** 在安全模型弹窗选择任一内置提供商并保存
- **THEN** Select 选项、收起后的选中值和保存后的列表行显示相同的官方供应商图标与名称

#### Scenario: 自定义提供商图标

- **WHEN** 在安全模型弹窗选择「自定义」
- **THEN** 选项、当前选中值和保存后的列表行均显示固定的 `BlocksIcon` 与名称「自定义」

#### Scenario: 未知提供商兜底

- **WHEN** 安全模型数据包含目录中不存在的 provider key
- **THEN** 提供商列显示 `BlocksIcon` 与该原始 key，不显示破图或错误的内置供应商名称

#### Scenario: 被引用删除拦截

- **WHEN** 删除被「越狱防护」引用的「审核专用模型」
- **THEN** toast 展示「该安全模型仍被 1 条 AI 规则使用」，模型保留

#### Scenario: 密钥不回显

- **WHEN** 编辑安全模型
- **THEN** API Key 输入框为空且 placeholder 提示留空保持不变，保存后列表无密钥字段
