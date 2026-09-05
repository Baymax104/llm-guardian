# Proposal: feat-safety-rule-model-pages

## Why

安全模块前端还差「安全规则」分组两个页面：规则管理（/safety/rules）与安全模型（/safety/models）。本变更按需求 1.0 与 UI 设计 1.0 用 mock 数据完成两页全部样式与交互，收口安全模块 1.0 前端。

## What Changes

- `web/src/pages/SafetyRules/index.tsx`（覆写占位页）：
  - 过滤 Tabs（全部/基础/AI）+ 规则表格：状态 Switch、名称、类型 badge、判定对象 badge、引用代理数、更新时间、操作（编辑/删除）。
  - 两步新建向导：Step1 五张类型卡片（词表匹配/模式匹配/长度限制/JSON 校验/AI 审核）；Step2 动态表单（公共字段 + 按类型分支）。
  - 公共字段：名称、判定对象 segmented（输入/输出，带方向语义配色）、启停开关。
  - 类型字段：词表（any/all + mono textarea 每行一词实时计数 + 导入 .txt）；模式（预定义 select 邮箱/URL/IP 或自定义正则失焦校验）；长度（数字 ≥1）；JSON（说明文案）；AI（安全模型单选、强度三档滑块、提示词大编辑框 + 内置片段下拉插入光标处）。
  - 违规判定（命中时违规/未命中时违规）仅基础四类展示；**编辑时类型锁定**；删除提示将从 N 个代理解绑。
- `web/src/pages/SafetyModels/index.tsx`（覆写占位页）：
  - 模型表格：名称、提供商徽标、模型 ID（mono）、被引用数、创建时间、操作（编辑/删除）；删除被引用时 toast 展示后端 409 文案。
  - 编辑弹窗：名称/提供商（联动 base_url）/Base URL/API Key（编辑留空=不变）/模型 ID。
- 契约补齐：`SafetyModelCreatePayload` 增加 `api_key?: string`，mock 层存储但永不回显（与代理密钥同模式）。
- 强度滑块按 m0379 修订：三档从宽到严、轨道 green→red 渐变、UI 不出现任何分数数值。

## Out of Scope

- 真实后端实现（仍走 mock）；JSON schema 编辑（后续版本）；规则执行统计。
