# 提案：提供商目录与代理表单微调（1.1）

## Why

版本 1.0 交付后使用反馈汇总：代理表单存在文案冗余与可编辑性限制、Kimi 彩色图标在浅色背景不可见、智谱提供商命名与产品线需要更新（GLM 改名、新增 Coding Plan 专属端点）。本变更集中落地 docs/功能微调1.1.md 中的 6 项 UI 微调与版本号 1.1.0。

## What Changes

- 代理编辑弹窗：「上游 API Key」标签改为「模型 API Key」；移除模型 ID 下方的「转发请求时替换 model 参数的上游模型标识」说明文案。
- Base URL 输入框：移除「内置提供商时只读」限制——选择提供商仅预填充，用户可二次编辑。
- 提供商目录（`llmProviders.ts`）：Moonshot Kimi 图标改用单色变体（currentColor，浅色背景黑/深色背景白）；「智谱 GLM」更名「智谱 AI」；新增「智谱 AI Coding Plan」（zai 图标，baseUrl `https://open.bigmodel.cn/api/coding/paas/v4`）。
- 版本号：`web/package.json` 1.0.0 → 1.1.0；`pyproject.toml` 0.1.0 → 1.1.0。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `safety-proxy-pages`：代理编辑表单 requirement（标签文案、说明移除、base_url 可编辑）。
- `safety-frontend-foundation`：提供商目录 requirement（Kimi 单色图标、智谱命名、新增 Coding Plan 条目）。

## Impact

- 前端：`web/src/constants/llmProviders.ts`、`web/src/pages/Proxies/index.tsx`、`web/src/assets/providers/kimi.svg`（替换为 mono 变体）、`docs/SOURCES.md`（哈希更新）。
- 版本：`web/package.json`、`pyproject.toml`。
- 兼容性：`provider` key 存量数据不受影响（zhipu key 不变，仅 label 变化；新增 key `zhipu-coding` 不影响存量）。
