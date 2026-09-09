## 1. 数据模型与迁移

- [x] 1.1 `uv add pyahocorasick`；`app/models/enums.py` 新增安全模块枚举（SafetyRuleType/RuleTarget/MatchMode/ViolateOn/PatternPreset/PatternSource/AiIntensity，字符串值与前端一致）
- [x] 1.2 新增 5 个模型文件（proxy/proxy_rule/api_key/safety_rule/safety_model，user FK + unique_together + TimestampMixin）并注册进 `app/models/__init__.py`
- [x] 1.3 生成 Aerich 迁移并审查提交；`uv run python -m app db upgrade` 本地实测通过

## 2. Schemas 与 Repositories

- [x] 2.1 `app/schemas/safety.py`：代理/规则/模型/API Key 的 Create/Update schema 与五种规则 Config 判别校验模型
- [x] 2.2 `app/repositories/`：proxy（slug 唯一检查/列表含 rule_count/绑定读写清理）、api_key（按 key 查询）、safety_rule（usage_count）、safety_model（usage_count）四个仓储

## 3. 管理服务与规则引擎

- [x] 3.1 `rule_engine.py`：四类基础规则纯函数评估（词表 pyahocorasick any/all、模式预定义+自定义 search、长度字符数、JSON 解析）+ violate_on 方向
- [x] 3.2 `safety_review_service.py`：AI 审核模板、httpx 调用、0–100 分数解析、三档阈值常量、fail-open
- [x] 3.3 四个管理服务：proxy_admin（CRUD/启停/绑定替换/级联清理）、api_key（生成 lg-48hex/掩码）、safety_rule（config 校验/唯一名/删除清理绑定）、safety_model（引用 409 保护）；注册进 Container
- [x] 3.4 pytest 单测：规则引擎、AI 审核解析与 fail-open、四服务唯一性/隔离/密钥留空/级联语义

## 4. API 路由与网关

- [x] 4.1 四组管理路由（/proxies /api_keys /safety_rules /safety_models，get_current_user）挂载进 v1_router，Container wiring 配置
- [x] 4.2 `proxy_gateway_service.py` + `app/api/proxy_gateway.py`：API Key 鉴权、slug 定位、输入审核、httpx 透传转发（model 替换）、非流式输出审核、流式 SSE 逐块转发与违规中止/结束标记、OpenAI 兼容错误对象
- [x] 4.3 网关单测（鉴权失败/定位失败/输入违规/透传替换/输出违规，mock httpx 与仓储）

## 5. 菜单与播种

- [x] 5.1 `navigation.py` 追加「模型代理」「安全规则」菜单组（结构与 mock 注入一致）；普通用户默认菜单路径并入
- [x] 5.2 `sync_default_role_permissions` 幂等补齐存量普通用户角色的安全模块菜单路径

## 6. 前端切换与验证

- [x] 6.1 `MOCK_SAFETY_ENABLED = false`；`pnpm lint` / `pnpm build` 通过
- [x] 6.2 `uv run python -m pytest app/tests` 全绿；bootstrap 本地实测（迁移+播种+API 目录）
- [x] 6.3 OpenAPI 导出质量门禁 + `apifox import` 同步接口定义
- [x] 6.4 起服务 playwright 真实链路冒烟：登录→菜单→四页 CRUD→绑定→API Key 明文一次性→代理端点违规拦截（mock 上游）；清理全部进程
