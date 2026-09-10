# Design: feat-json-schema-rule

## Context

- 判定链路：`_match_json` 是纯函数（`app/services/rule_engine.py`），无 DB/网络依赖，语义「命中=违规」（受 `violate_on` 反转）。
- 规则配置流：前端表单 `buildConfig` → POST config（dict）→ 后端 `JsonConfig`（pydantic）判别校验 → `SafetyRule.config`（JSONField）。
- 前端栈：React 19.2.4 + Tailwind v4 + Radix（shadcn 风格 `components/ui/`）；表单弹窗为 Radix Dialog。
- 选型结论（探索记录）：`@ht-rnd/json-schema-editor` 2.0.8——headless core（`useJsonSchemaEditor` hook）+ 官方 shadcn/ui 风格 copy-paste 组件；备选 `jsonjoy-builder` 因 peer 强制 monaco-editor（违背「不用 editor」）被否决。

## Goals / Non-Goals

- Goals：json 规则支持可选 JSON Schema 结构校验；图形化 schema 编辑；存量规则零迁移兼容。
- Non-Goals：不做 schema 版本管理/历史；不支持远程 $ref（http 引用）；不做 schema 导入导出文件（1.1.1 范围外）。

## Decisions

### D1. schema 存储于 config（`config.schema`），模式隐式

不新增独立「校验模式」枚举字段：`schema` 字段缺失=格式校验，存在=结构校验（结构校验天然涵盖格式——解析失败即无法通过校验）。前端 UI 仍提供显式模式切换（格式校验 / Schema 校验），切换到格式校验时前端剔除 `schema` 字段。避免双状态（模式字段与 schema 字段可能不一致）。

### D2. 判定语义（rule_engine 纯函数）

```python
def _match_json(config: dict, text: str) -> bool:
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return True                      # 非法 JSON：命中
    schema = config.get("schema")
    if schema is None:
        return False                     # 合法 JSON 且未配置 schema：未命中
    validator = _resolve_validator(schema)   # 按 $schema 选 Draft，缺省 Draft 2020-12
    return not validator.is_valid(parsed)    # 校验不通过：命中
```

- `_resolve_validator`：读 `schema.get("$schema")`，无法识别的声明按未命中处理并 warning（fail-open；jsonschema 新版已弃用未知声明回退行为）；可识别/无声明时经 `jsonschema.validators.validator_for` 分派（缺省 Draft 2020-12）；校验器执行异常同样按未命中处理。
- `violate_on == "miss"` 反转逻辑复用 `evaluate_basic_rule` 外层，不改。
- Draft 差异（如 Draft-07 的 `definitions` vs 2020-12 的 `$defs`）由编辑器产出时按 `$schema` 正确生成，后端只负责按声明分派。

### D3. 后端 schema 合法性校验（保存时）

`JsonConfig.schema: dict | None`，field_validator 内 `jsonschema.validators.validator_for(schema).check_schema(schema)`，非法时 `ValueError`（转 422「规则配置无效(schema): ...」），与既有 `_validate_config` 错误文案模式一致。空 dict `{}` 视为未配置（前端保证；后端容错同 None）。

### D4. 前端编辑器接入（两级降级策略）

1. **优先**：copy-paste 官方 `components/ui/json-schema-editor`（shadcn 风格，与本仓 `components/ui/` 同构）到 `web/src/components/ui/`，按本仓主题 token 微调。
2. **退路**：若组件与 Tailwind v4 token 不兼容，仅用 headless `useJsonSchemaEditor` hook，以本仓 Input/Select/Button/Switch 自搭字段行 UI（工作量可控，hook 已抽象字段树状态）。

表单集成：json 分支渲染「校验模式」Segmented（格式校验 / Schema 校验）+ Schema 模式下 `<JsonSchemaEditor rootType="object" defaultValue={schema} onChange={...} showOutput={false} />`。编辑器区域限高滚动（max-h-72），Dialog 宽度 `sm:max-w-lg → sm:max-w-2xl`（仅 json 类型时）。

状态管理：`RuleFormValues` 增加 `json_schema: Record<string, unknown> | null`（null=格式校验模式）；`selectRuleType` 切换时重置为 null；`buildConfig` json 分支输出 `{ violate_on, ...(json_schema ? { schema: json_schema } : {}) }`；`buildFormValues` 回填。表单校验：Schema 模式下编辑器 errors 非空时阻止提交（错误文案「Schema 定义存在错误，请修正」）。

### D5. 测试策略

- 后端单测：`test_rule_engine.py` 扩展 json schema 场景（匹配通过/不通过/非法 JSON/无 schema 兼容/未知 $schema 容错/嵌套必填）；`test_safety_admin_services.py` 增加 JsonConfig schema 保存校验（合法通过/非法 422/空 dict 兼容）。
- 前端：既有 lint/build + playwright 手工冒烟（创建/编辑/回填/切换模式/Esc/深色主题）。

## Risks / Trade-offs

- `@ht-rnd/json-schema-editor` 社区规模小（ht-rnd 组织）：以 copy-paste 组件方式引入，锁定版本后实质上是「自有代码」，升级压力小。
- jsonschema 库性能：`validator_for` + `is_valid` 单次微秒级，网关链路每请求最多数条 json 规则，可忽略；不预编译缓存（YAGNI，若未来成为热点再议）。
- Dialog 内嵌编辑器高度：限高滚动方案避免弹窗超屏。

## Migration Plan

无迁移。存量规则无 `schema` 字段自然回退格式校验；前端编辑存量 json 规则默认进格式校验模式。

## Open Questions

无。

## 实施修订（实现完成后同步）

1. **npm 包不可用 → 全量移植 core（D4 修订）**：`@ht-rnd/json-schema-editor` 的 npm dist 构建把全部依赖（含私有旧版 react-hook-form）bundle 进 `main.es.js`，与本仓 react-hook-form 7.87.0 形成双实例，`useFieldArray` 跨实例报 `Cannot read properties of undefined (reading 'delete')`。改为从 GitHub repo `src/lib/core/` 全量 copy-paste 到本仓 `web/src/lib/json-schema-editor/`（7 文件），UI 三组件（editor/form/settings）import 指向本仓 core；`pnpm remove @ht-rnd/json-schema-editor`，显式依赖 ajv/ajv-formats/zod/@hookform/resolvers。eslint 对移植目录豁免 no-explicit-any、set-state-in-effect、no-useless-assignment。
2. **http `$schema` 规范化（D2 修订）**：编辑器产出的 `$schema` 为 `http://json-schema.org/draft/2020-12/schema`，而 jsonschema 注册表仅收录 https URI，导致 `validator_for(schema, default=None)` 返回 None 走 fail-open（schema 校验被整体跳过——网关实测发现）。`_match_json` 在探测前将 `$schema` 的 `http://json-schema.org/` 前缀规范化为 https（浅拷贝 dict，不改存库数据），未知声明仍 fail-open。
3. **模式状态显式化（D4 表单集成修订）**：原设计「json_schema 是否为 null」隐式表达模式，切换到格式校验会丢失已编辑 schema。实现改为 `RuleFormValues.json_mode: 'format' | 'schema'` 显式双状态，切回 Schema 模式时编辑内容保留；`buildConfig` 仅在 `json_mode === 'schema' && json_schema` 时携带 schema 字段。
4. **SettingsDialog 草稿式重设计**：原设置弹窗整体滚动（header 随内容滚走）且设置项经 useFormContext 直写主 form（即时生效，无取消语义）。重设计为与全站统一的三段式（DialogHeader 固定 / DialogBody 唯一滚动区 / DialogFooter 取消+保存）：外层 SettingsDialog 在每次打开时对主 form 做 structuredClone 快照并以自增 token 作 key 挂载 DraftSettingsDialog；草稿层用快照初始化独立 useForm（同 formSchema resolver），取消/X/Esc 丢弃草稿（主 form 未被触碰），保存 `mainForm.reset(draftForm.getValues())` 应用（reset 触发 watch → onChange 同步宿主）。
