## MODIFIED Requirements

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
