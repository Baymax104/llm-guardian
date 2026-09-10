## MODIFIED Requirements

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
