# Design: feat-safety-rule-model-pages

## Context

ProviderBadge/RuleTypeBadge/TargetBadge 共享组件与 mock 层 CRUD（含 usage_count 派生计数、409 文案）已就绪。本变更实现两页 + 少量契约补齐。

## Goals / Non-Goals

- Goals: 两步向导、五类型动态表单、强度滑块、安全模型页按 UI 稿 1:1 落地；类型安全。
- Non-Goals: 不改导航/路由（已完成）；不做规则排序与分页（mock 全量，数据量小）。

## Decisions

### D1 两步向导用单 Dialog 内部 step 状态

`wizardStep: 'type' | 'form'`，Step1 卡片点击即进入 Step2 并聚焦名称；Step2 新建时显示「返回重选类型」，编辑时不显示（类型锁定为只读 badge）。避免嵌套 Dialog 的层级与焦点问题。

### D2 表单状态用扁平 values + 提交时构造判别联合

`RuleFormValues` 扁平持有全部类型字段（字符串为主），提交时按 rule_type 分支构造 `SafetyRuleConfig` 判别联合；编辑回填时反向解构。数字字段（max_length）在表单内以 string 存储、提交时 Number()，与项目 SystemSettings 模式一致。

### D3 强度滑块 = input[range] 0-2 + 渐变轨道

原生 range（min 0 max 2 step 1）叠在 green→amber→red 渐变轨道上，thumb 用 webkit slider-thumb 自定义；下方三档标签（宽松/标准/严格）高亮当前档；说明文案固定「越靠右审核越严格，拦截越灵敏」。不出现 0-100 分数（阈值是后端内部常量）。

### D4 片段插入 = textarea ref + 光标位置展开

工具栏 Select 选中片段后，取 textarea ref 的 selectionStart/End，将片段全文插入光标处并回写状态、重新聚焦。1.0 片段即 constants/safetySnippets.ts 两项。

### D5 安全模型密钥契约与代理对齐

`SafetyModelCreatePayload & { api_key?: string }`；mock StoredModel 存储 api_key，listModels 永不回显，update 空/缺省保持原值。编辑弹窗复用代理页的提供商联动模式。

### D6 AI 规则安全模型空态

Step2 选择安全模型时若列表为空：select 位置展示空态卡片（说明+「前往安全模型页创建」按钮，关闭向导并 navigate('/safety/models')）。

## Risks / Trade-offs

- 五类型表单分支多——用 `rule_type` 窄化渲染区块，保持单文件可读（约 900 行，与项目 AuditLog 页同量级）。
- 原生 range 在 Firefox 的 thumb 样式需额外 -moz 前缀选择器（一并写入）。

## Migration Plan

纯前端页面覆写 + mock 契约小补丁，无迁移。

## Open Questions

无（UI 稿已定稿）。
