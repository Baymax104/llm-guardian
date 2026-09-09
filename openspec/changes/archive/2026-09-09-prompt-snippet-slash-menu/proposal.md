## Why

AI 规则提示词的内置片段（越狱防护 / 暴力危险内容）目前通过表单角落的「插入片段」下拉按钮触发，入口与输入位置割裂：用户写提示词时需离开编辑框寻找按钮，且功能可发现性差。改用输入 `/` 触发的光标锚定选择弹窗（slash-command 交互，Slack/Notion/GitHub 惯例），让插入动作发生在写作心流内。

## What Changes

- 移除「规则提示词」FieldLabel 右侧的「插入片段」DropdownMenu 按钮及关联导入
- 新增提示词片段斜杠命令弹窗组件：在提示词 textarea 输入 `/`（行首或前导空白后）于光标像素位置弹出内置片段列表
- 弹窗内继续输入按 label/key 不区分大小写过滤；`↑↓` 导航、`Enter`/点击选中、`Esc` 关闭（不冒泡关闭宿主 Dialog）
- 选中后把触发符号 `/` 至光标间的查询文本替换为片段完整内容，光标落在插入文本末尾（沿用现有「展开为完整文本，非占位标签」语义）
- 提示词 Field 下新增 FieldDescription 引导文案（「输入 / 可快速插入内置提示词片段」），保证功能可发现
- 同步更新 `docs/UI设计1.0.md` 中「插入片段 ▾」交互描述

## Capabilities

### New Capabilities

- `prompt-snippet-menu`: 提示词片段斜杠命令弹窗——触发检测（含 IME composition 防误触）、光标像素定位（mirror 方案）、键盘导航、过滤与替换展开的通用前端交互能力。

### Modified Capabilities

- `safety-rule-model-pages`: AI 规则表单「提示词片段插入」需求的触发方式由 FieldLabel 下拉按钮改为 textarea 内 `/` 斜杠命令弹窗；「光标处展开为完整文本」语义不变，新增可发现性引导文案要求。

## Impact

- `web/src/components/`：新增 `PromptSnippetMenu.tsx`（触发检测 + mirror 定位 + 键盘导航 + 列表 UI）
- `web/src/pages/SafetyRules/index.tsx`：移除 DropdownMenu 插入入口与相关导入，Textarea 接入斜杠命令，FieldDescription 补引导
- `web/src/constants/safetySnippets.ts`：数据结构不变（复用）
- `docs/UI设计1.0.md`：248/258/395 行附近交互描述更新
- 无后端、无 schema、无依赖变更
