## MODIFIED Requirements

### Requirement: 接入信息展示

接入信息弹窗 SHALL 展示端点 URL、model 取值（调用标识）、鉴权方式说明与 curl 示例，端点 SHALL 为 `<代理调用 Base URL>/proxy/v1/chat/completions`，其中 Base URL SHALL 取应用标识配置的 `proxy_base_url`（去尾部斜杠），配置为空时 SHALL 回退前端页面 origin；SHALL 提供一键复制。

#### Scenario: 配置了代理调用地址

- **WHEN** 管理员已将 `proxy_base_url` 配置为 `https://api.example.com`，用户打开接入信息弹窗
- **THEN** 端点 URL 与 curl 示例使用 `https://api.example.com/proxy/v1/chat/completions`

#### Scenario: 未配置时回退

- **WHEN** `proxy_base_url` 为空，用户从前端 `https://console.example.com` 打开接入信息弹窗
- **THEN** 端点 URL 使用 `https://console.example.com/proxy/v1/chat/completions`

#### Scenario: curl 复制

- **WHEN** 点击 curl 示例的复制按钮
- **THEN** 剪贴板写入包含该代理调用标识与当前端点 URL 的 curl 命令并 toast「已复制」
