# 提案：管理员可配置的代理调用 Base URL

## Why

代理「接入信息」弹窗展示的调用端点当前使用前端页面 origin（`window.location.origin`）拼接 `/proxy/v1/chat/completions`。前端 origin 与后端服务地址可能不同（反代/独立域名/端口），调用方按此 URL 请求会失败。需要由管理员在系统设置中配置真实的后端对外地址。

## What Changes

- 应用标识设置（`application_config`）新增 `proxy_base_url` 字段：管理员可配置代理网关对外的 base URL（如 `https://api.example.com`）。
- `/api/v1/base/app_meta` 响应自动携带该字段（`ApplicationRuntimeSettings` 全量 dump），登录与否均可读，普通用户打开接入信息弹窗无需管理员权限。
- 系统设置 → 应用标识表单新增「代理调用 Base URL」输入框（可留空）。
- 代理接入信息弹窗的端点 URL 改为：`proxy_base_url`（去尾部斜杠）为空时回退 `window.location.origin`，拼接 `/proxy/v1/chat/completions`。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `safety-proxy-pages`：接入信息弹窗的端点 URL 数据来源从「前端 origin」改为「应用标识配置的 proxy_base_url（空则回退前端 origin）」。
- `runtime-config`：应用标识配置组（`application_config`）新增 `proxy_base_url` 字段及校验（可空；非空时须为 http/https 前缀，去尾部斜杠归一化），`/base/app_meta` 自动下发。

## Impact

- 后端：`app/schemas/runtime_config.py`（ApplicationRuntimeSettings）、`app/schemas/system_settings.py`（ApplicationSettingsUpdate）、现有 DB 记录无需迁移（读时 merge 出厂默认，新字段默认空串）。
- 前端：`web/src/types/api.ts`、`web/src/utils/appMeta.ts`、`web/src/pages/SystemSettings/index.tsx`（应用标识表单）、`web/src/pages/Proxies/index.tsx`（接入信息弹窗）。
- 无破坏性变更：字段可空、默认行为与现状一致（回退前端 origin）。
