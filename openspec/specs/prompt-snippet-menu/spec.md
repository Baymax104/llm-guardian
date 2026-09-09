# prompt-snippet-menu Specification

## Purpose
TBD - created by archiving change prompt-snippet-slash-menu. Update Purpose after archive.
## Requirements
### Requirement: 斜杠触发检测

组件 SHALL 在受控 textarea 的输入或光标移动后检测斜杠触发：从光标位置向前查找最近的 `/`，仅当该 `/` 位于行首或其前一字符为空白字符，且 `/` 到光标之间不含空白字符时，视为有效触发并激活片段弹窗。IME composition 进行期间 SHALL NOT 触发检测；composition 结束后 SHALL 重新检测。

#### Scenario: 行中输入触发

- **WHEN** textarea 内容为空，用户输入 `/`
- **THEN** 片段弹窗在光标位置激活

#### Scenario: 空白后触发

- **WHEN** 光标前文本为 `请审核 `，用户继续输入 `/`
- **THEN** 片段弹窗激活，query 为空

#### Scenario: 非空白后不触发

- **WHEN** 光标前文本为 `https:/`（`/` 前一字符为 `:`）或 `a/b/`
- **THEN** 片段弹窗不激活

#### Scenario: IME 防误触

- **WHEN** 中文输入法 composition 未确认时输入了 `/` 组合
- **THEN** composition 期间弹窗不激活，确认上屏后按最终文本重新判定

### Requirement: 光标锚定弹窗

片段弹窗 SHALL 定位在 textarea 内当前光标的像素位置（通过 mirror 镜像计算），SHALL 使用 portal 渲染于宿主 Dialog 之上，SHALL NOT 抢占 textarea 焦点，SHALL 在空间不足时自动翻转方向。

#### Scenario: Dialog 内弹出

- **WHEN** 在新建 AI 规则 Dialog 的提示词框输入 `/`
- **THEN** 弹窗出现在光标附近，textarea 保持焦点且可继续输入

### Requirement: 过滤与键盘导航

弹窗激活期间，`/` 到光标之间的文本 SHALL 作为过滤词，对片段 label 与 key 做不区分大小写的子串匹配；SHALL 支持 `↑↓`（或 `ArrowUp/ArrowDown`）切换高亮项、`Enter` 或 `Tab` 选中高亮项、`Esc` 关闭弹窗且事件 SHALL NOT 冒泡影响宿主 Dialog。过滤无命中时 SHALL 展示不可选中的空态提示并保持弹窗打开。

#### Scenario: 过滤

- **WHEN** 输入 `/越`（片段 label 为「越狱防护」）
- **THEN** 列表仅显示「越狱防护」

#### Scenario: 键盘选中

- **WHEN** 弹窗激活时按 `↓` 再按 `Enter`
- **THEN** 高亮项片段被插入，弹窗关闭

#### Scenario: Esc 不冒泡

- **WHEN** 弹窗激活时按 `Esc`
- **THEN** 仅弹窗关闭，宿主新建规则 Dialog 保持打开

#### Scenario: 无匹配空态

- **WHEN** 输入 `/xyz` 无任何片段命中
- **THEN** 弹窗显示「无匹配片段」空态，删除字符后列表恢复

### Requirement: 选中替换展开

选中片段后，组件 SHALL 将 textarea 值中从触发 `/` 起始位置到当前光标的文本替换为片段完整内容（展开为完整文本，非占位标签），光标 SHALL 落在插入文本末尾，替换 SHALL 经由受控 onChange 流更新。

#### Scenario: 展开替换

- **WHEN** textarea 内容为 `前置说明 /vio`，光标在末尾，选中「暴力危险内容」片段
- **THEN** 内容变为 `前置说明 ` + 片段完整文本，光标位于片段文本末尾

### Requirement: 片段数据来源解耦

组件 SHALL 通过 props 接收片段列表（`{key, label, content}[]`），SHALL NOT 耦合片段数据的具体来源，数据由接入方（当前为前端常量 `safetySnippets`）提供。

#### Scenario: 数据来源切换无感

- **WHEN** 接入方将片段来源从前端常量替换为接口数据（结构不变）
- **THEN** 组件交互行为不变

