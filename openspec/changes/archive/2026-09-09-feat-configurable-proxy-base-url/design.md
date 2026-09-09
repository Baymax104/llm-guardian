# 设计：管理员可配置的代理调用 Base URL

## D1 字段与归一化

- `ApplicationRuntimeSettings.proxy_base_url: str = Field(default="", ...)`——出厂默认空串。
- `ApplicationSettingsUpdate` 增加 `proxy_base_url`，纳入现有 `normalize_text` validator 列表；新增 model_validator：非空时必须以 `http://` 或 `https://` 开头（不强制完整 URL 语法，避免误伤内网地址/端口形式），并去掉全部尾部 `/`。
- DB 无需迁移：`system_setting.value` 为 JSONField，读路径 `build_application_detail` 已做「出厂默认 + 存储值」merge，旧记录自动补默认空串。

## D2 下发通道

`/base/app_meta` 直接返回 `runtime_config.application.model_dump()`，`ApplicationRuntimeSettings` 加字段后响应自动携带，无需改端点。该端点 `noNeedToken`，普通用户/登录页均可读，满足接入信息弹窗的读取需求（系统设置管理端读写沿现有 `/system_settings/application`）。

写路径原子性沿用现有 `update_application_settings`：DB 成功 → 替换 `runtime_config.application` 引用 → 前端 `dispatchAppMetaUpdated` 广播。

## D3 前端消费

- `ApplicationSettings` 类型与 `defaultAppMeta` 增加 `proxy_base_url: string`（默认 `''`）。
- 系统设置应用标识表单：新增 Input（label「代理调用 Base URL」，description 说明留空时使用当前页面地址；无本地校验，错误提示由后端 422 信封返回）。
- Proxies 接入信息弹窗：`const base = (appMeta.proxy_base_url || window.location.origin).replace(/\/+$/, '')`，`endpointUrl = base + PROXY_ENDPOINT_PATH`。组件内 `useAppMeta()` 取值。

## D4 已知权衡

- 不在后端做 DNS/连通性校验：该值是「对外宣称的地址」，是否可达由管理员保证。
- `http://` 前缀校验放行 IP/端口/路径形式（如 `http://10.0.0.1:9999`），不做更严格 URL 解析。
