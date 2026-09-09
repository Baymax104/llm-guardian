# 任务：管理员可配置的代理调用 Base URL

## 1. 后端

- [x] 1.1 `ApplicationRuntimeSettings` 增加 `proxy_base_url` 字段（默认空串）
- [x] 1.2 `ApplicationSettingsUpdate` 增加 `proxy_base_url`：纳入 normalize_text；model_validator 校验非空时 http/https 前缀 + 去尾部斜杠
- [x] 1.3 单测：合法值归一化（去尾斜杠）、非法前缀 422、空串放行（并入 test_system_settings.py）

## 2. 前端

- [x] 2.1 `ApplicationSettings` 类型与 `defaultAppMeta` 增加 `proxy_base_url`
- [x] 2.2 系统设置应用标识表单新增「代理调用 Base URL」输入框（含说明文案，接入提交 payload）
- [x] 2.3 Proxies 接入信息弹窗：`useAppMeta()` 取 `proxy_base_url`（去尾斜杠，空回退 `window.location.origin`）拼接端点 URL 与 curl 示例

## 3. 验证

- [x] 3.1 `uv run python -m pytest app/tests` 全绿
- [x] 3.2 `pnpm lint` 与 `pnpm build` 通过
- [x] 3.3 playwright：设置页修改 proxy_base_url → 保存 → 接入信息弹窗 URL 生效；清空 → 回退 origin；app_meta 事件广播后弹窗即时更新
