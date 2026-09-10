# safety-rule-model-pages Specification

## Purpose
TBD - created by archiving change feat-safety-rule-model-pages. Update Purpose after archive.
## Requirements
### Requirement: 规则管理页列表与过滤

`/safety/rules` 页面 SHALL 以 Tabs（全部/基础/AI）过滤规则并以表格展示：启停 Switch、名称、类型 badge（词表 indigo/模式 cyan/长度 amber/JSON teal/AI violet）、判定对象 badge（输入 blue/输出 violet）、引用代理数、更新时间、操作（编辑/删除），SHALL 提供空态「还没有安全规则」。

#### Scenario: 类型过滤

- **WHEN** 切换到「AI」Tab
- **THEN** 列表仅显示 rule_type 为 ai 的规则（如「越狱防护」）

### Requirement: 两步新建向导

新建规则 SHALL 先展示五张类型卡片（词表匹配/模式匹配/长度限制/JSON 校验/AI 审核），选择后进入动态表单；新建过程中 SHALL 可返回重选类型；**编辑时类型 SHALL 锁定**不可更改。

#### Scenario: 类型锁定

- **WHEN** 编辑「敏感词拦截」
- **THEN** 类型显示为词表匹配 badge 且不可切换到其他类型

### Requirement: 五类规则配置表单

Step2 表单 SHALL 按类型渲染：词表（any/all 匹配 + mono 词表 textarea 每行一词实时计数 + 导入 .txt 合并去重）；模式（预定义 select 邮箱/URL/IP 或自定义正则 mono 且失焦校验合法性）；长度（数字输入 ≥1）；JSON（校验模式 segmented「格式校验 / Schema 校验」+ Schema 模式下嵌图形化 JSON Schema 编辑器，SHALL NOT 提供直接编写 schema 源码的代码编辑器）；AI（安全模型单选 select 空态引导跳转安全模型页、强度三档滑块、提示词大编辑框 + 输入 `/` 唤起的内置片段弹窗在光标处展开插入 + 「输入 / 可快速插入内置提示词片段」引导文案，SHALL NOT 再提供 FieldLabel 旁的片段下拉按钮）。公共字段：名称、判定对象 segmented、启停。违规判定 radio（命中时违规默认/未命中时违规）SHALL 仅基础四类展示。

#### Scenario: JSON Schema 图形化编辑

- **WHEN** json 规则选择「Schema 校验」模式
- **THEN** 展示图形化 schema 编辑器（字段增删改、类型选择、必填勾选、嵌套 object/array），编辑器产出标准 JSON Schema 存入 `config.schema`；存在校验错误时无法提交
- **WHEN** json 规则选择「格式校验」模式
- **THEN** 不提交 `schema` 字段（存量规则编辑默认进入此模式）

#### Scenario: 词表计数

- **WHEN** 词表 textarea 输入 3 行内容
- **THEN** 显示「共 3 个词」实时计数

#### Scenario: 非法正则

- **WHEN** 自定义正则输入 `[a-` 并失焦
- **THEN** 该字段显示正则校验错误且无法提交

#### Scenario: 片段插入

- **WHEN** 在提示词编辑框输入 `/` 唤起片段弹窗，选中「越狱防护」片段
- **THEN** 触发符号与过滤词被替换为片段全文，展开于原输入位置

#### Scenario: 片段功能可发现

- **WHEN** 查看 AI 规则表单的提示词字段
- **THEN** 字段下方展示「输入 / 可快速插入内置提示词片段」引导文案

### Requirement: 强度滑块

AI 规则的判定强度 SHALL 为三档滑块（宽松/标准/严格，从左到右从宽到严），轨道 SHALL 为 green→red 渐变，UI SHALL NOT 出现任何分数数值，SHALL 附说明「越靠右审核越严格，拦截越灵敏」。

#### Scenario: 无分数展示

- **WHEN** 拖动强度滑块到最右档
- **THEN** 标签高亮「严格」，页面不出现 0-100 的阈值数字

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

