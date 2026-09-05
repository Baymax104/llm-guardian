# Proposal: feat-safety-proxy-pages

## Why

安全模块 mock 地基（feat-safety-mock-foundation）已就绪，本变更落地「模型代理」分组的两个页面：代理管理（/proxies）与 API Key（/api-keys）。按需求 1.0 与 UI 设计 1.0，用 mock 数据实现完整的样式与交互，为后端实现推导前端契约。

## What Changes

- `web/src/pages/Proxies/index.tsx`（覆写占位页）：
  - 代理表格：状态 Switch、名称、调用标识（mono+复制）、模型提供商（缩写徽标+名称）、模型 ID（mono）、规则数 badge、更新时间、操作（接入信息/编辑/删除）。
  - 编辑/新建弹窗：名称、调用标识（`^[a-zA-Z0-9_-]{2,64}$` 客户端校验）、模型提供商 select（内置提供商自动填充只读 base_url；自定义可输入并校验 URL）、上游 API Key（password，编辑时留空=不变）、模型 ID、启停开关。
  - 接入信息弹窗：端点 URL、model 取值、鉴权方式、curl 示例（可复制）。
  - 规则绑定抽屉（Sheet）：门控图示（调用方→输入规则→上游模型→输出规则→调用方）、输入/输出分组 checkbox、停用规则灰显、保存绑定。
  - 删除确认：提示将解绑 N 条规则。
  - 空态：「还没有代理。创建第一个代理，把上游模型接入守门链路」。
- `web/src/pages/ApiKeys/index.tsx`（覆写占位页）：
  - Key 表格：名称、掩码（mono）、创建时间、删除。
  - 新建弹窗仅填名称 → 提交后切换为一次性展示态（完整 key mono 展示+复制+「关闭后无法再次查看」警示）。
  - 空态文案。
- 提示反馈统一走 useErrorHandler（toast），动词一致性（已创建/已保存/已删除/已复制）。

## Out of Scope

- 真实后端接口（仍走 mock 双轨层）。
- 规则管理/安全模型页面（步骤 3）。
- 统计、测试连接（后续版本）。
