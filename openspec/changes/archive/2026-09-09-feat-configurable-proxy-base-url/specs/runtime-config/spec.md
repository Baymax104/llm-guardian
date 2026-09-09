## ADDED Requirements

### Requirement: 应用标识代理调用地址配置

应用标识配置组（`application_config`）SHALL 新增 `proxy_base_url` 字段：出厂默认空串；更新时 SHALL 去除首尾空白与尾部 `/`，非空值 MUST 以 `http://` 或 `https://` 开头，否则拒绝；已有 DB 记录无需迁移（读路径 merge 出厂默认自动补空串）。`GET /api/v1/base/app_meta` 响应 SHALL 携带该字段（随 `ApplicationRuntimeSettings` 全量输出）。

#### Scenario: 管理员设置代理调用地址

- **WHEN** 管理员在应用标识表单提交 `proxy_base_url = "https://api.example.com/"`
- **THEN** 保存成功，回显值为 `https://api.example.com`（尾部斜杠被去除），`app_meta` 响应携带该值

#### Scenario: 非法值被拒绝

- **WHEN** 提交 `proxy_base_url = "ftp://example.com"` 或 `"api.example.com"`
- **THEN** 返回 422 校验错误，原值不变

#### Scenario: 留空保持回退行为

- **WHEN** `proxy_base_url` 为空串
- **THEN** `app_meta` 返回空串，接入信息弹窗回退使用前端页面 origin
