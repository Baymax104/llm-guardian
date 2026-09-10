# Tasks: feat-json-schema-rule

## 1. 后端

- [x] 1.1 `uv add jsonschema`；`app/schemas/safety.py` 的 `JsonConfig` 增加可选 `schema: dict | None`，field_validator 调 `validator_for(schema).check_schema(schema)`，错误 msg「规则配置无效(schema): ...」；空 dict 视为未配置
- [x] 1.2 `app/services/rule_engine.py` `_match_json` 扩展：解析失败命中；`schema` 存在时 `validator_for`（缺省 Draft202012）`is_valid` 不通过命中；未知 `$schema` 按 fail-open 处理（warning + 未配置）
- [x] 1.3 `app/tests/test_rule_engine.py` 增加 schema 场景用例（通过/不通过/无 schema 兼容/未知 $schema/嵌套必填）
- [x] 1.4 `app/tests/test_safety_admin_services.py` 增加 JsonConfig 保存校验用例（合法/非法 422/空 dict）
- [x] 1.5 `uv run python -m pytest app/tests` 全绿

## 2. 前端

- [x] 2.1 `pnpm add @ht-rnd/json-schema-editor`；评估 copy-paste 官方 shadcn 组件 vs headless hook 自搭（按 design D4 两级策略），落地编辑器到 `web/src/components/ui/`（或 `components/JsonSchemaRuleEditor.tsx`）
- [x] 2.2 `web/src/types/api.ts` `JsonConfig` 加 `schema?: Record<string, unknown>`
- [x] 2.3 `web/src/pages/SafetyRules/index.tsx`：`RuleFormValues` 加 `json_schema`；json 分支渲染校验模式 segmented + 图形化编辑器（限高滚动，json 类型时 Dialog 加宽至 sm:max-w-2xl）；`selectRuleType` 重置；`validateRuleForm` Schema 错误阻止提交；`buildConfig`/`buildFormValues` 适配
- [x] 2.4 `pnpm lint`（0 error）与 `pnpm build` 通过

## 3. 验证与收尾

- [x] 3.1 playwright 冒烟：创建 json 规则（Schema 模式，编辑器加字段/类型/必填）→ 保存 → 编辑回填（模式与 schema 正确）；切换格式校验模式保存（无 schema 字段）；编辑器校验错误阻止提交；深色主题渲染；console 0 error
- [x] 3.2 网关实测：绑定 schema 规则到代理，构造不匹配 JSON 输入 → 400 safety_violation；匹配输入 → 透传上游
- [x] 3.3 `openspec validate feat-json-schema-rule` 通过；清理进程与临时产物
- [x] 3.4 实施反馈：SettingsDialog 重设计为三段式草稿弹窗（header 固定/滚动仅 body/footer 取消+保存，快照隔离，保存经 reset 应用）；规则表单 Schema 区去外层边框与冗余文案；已同步 design.md 实施修订
