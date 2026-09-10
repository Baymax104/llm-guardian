# Proposal: feat-json-schema-rule

## Why

1.1.1 需求（docs/功能微调1.1.md）：JSON 校验规则当前仅做格式校验（`json.loads` 失败即命中），无法约束结构。LLM 网关场景中，调用方期望上游返回符合预期结构的 JSON（如工具调用输出、结构化抽取结果），仅有格式校验不足以拦截结构漂移。

需求同时要求：schema 的编写不能依赖代码编辑器，应提供图形化操作方式，并优先采用成熟组件。

## What Changes

- 后端
  - `jsonschema` 成为直接依赖（此前作为 guardrails-ai 传递依赖被移除）。
  - `JsonConfig` 增加可选 `schema` 字段（JSON Schema 对象）；保存时校验 schema 本身合法性（按 `$schema` 声明或默认 Draft 2020-12）。
  - `_match_json` 语义扩展：解析失败=命中；配置了 `schema` 且实例校验不通过=命中；`violate_on` 方向语义不变。
  - 兼容性：存量 json 规则 config 无 `schema` 字段，行为保持纯格式校验。
- 前端
  - 引入 `@ht-rnd/json-schema-editor`（headless core，Apache-2.0，peer 仅 react 18/19），采用其 shadcn/ui 风格组件与本项目 `components/ui/` 同构。
  - json 规则表单改为「校验模式：格式校验 / Schema 校验」；Schema 模式嵌入图形化编辑器（字段增删、类型选择、必填勾选、嵌套 object/array、$defs/$ref），AJV 实时校验。
  - `RuleFormValues` / `buildConfig` / `buildFormValues` / `validateRuleForm` / `types/api.ts` 同步扩展。

## Capabilities

### Modified

- `safety-backend`：JSON 规则判定语义从「格式校验」扩展为「格式 + 可选 JSON Schema 结构校验」。
- `safety-rule-model-pages`：json 规则表单增加校验模式切换与图形化 Schema 编辑器。

## Impact

- 依赖：后端 `uv add jsonschema`；前端 `pnpm add @ht-rnd/json-schema-editor`（其运行时依赖 ajv/zod/react-hook-form/nanoid 等常规包）。
- 无数据库迁移：`SafetyRule.config` 为 JSONField，schema 存于 config 内。
- 无 API 路由变化：复用既有 create/update 端点，仅 config 载荷扩展。
- 风险：编辑器组件为本仓首次引入第三方 UI 组件，需验证与 Tailwind v4 / Radix 栈的兼容；若 copy-paste 组件风格不搭，退回纯 headless hook 自搭 UI（设计决策见 design.md）。
