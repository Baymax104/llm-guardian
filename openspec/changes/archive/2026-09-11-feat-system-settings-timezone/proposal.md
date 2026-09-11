# Proposal: feat-system-settings-timezone

## Why

需求 1.2 附带功能点（docs/需求文档1.2.md「附带功能点（系统设置调整）」）：

1. 仪表盘明细时间列刚完成本地时区格式化（`toLocaleString('zh-CN')`，按浏览器时区），但服务器存储为 naive 本地时间，浏览器与服务器时区不一致时展示有偏移风险；且多用户跨时区协作时需要统一的展示时区。
2. 系统设置「运行与通知」板块的「当前环境」来自部署环境变量（APP_ENV），对管理员无配置价值，属于噪音字段。
3. 「代理调用 Base URL」是运行期网络配置，放在「应用标识」板块语义不当，应归入「运行与通知」。

## What Changes

- 后端
  - `ApplicationRuntimeSettings` 新增 `timezone`（默认 `'Asia/Shanghai'`），经 `/base/app_meta` 免登录下发。
  - 应用设置 schema：新增 `timezone` 文本字段（trim + 非空），删除 `environment` 字段及保存链路（`settings.APP_ENV` 环境变量本身保留，仅内部日志使用）。
  - `/base/overview` 下发数据删除 `environment` 键。
- 前端
  - 系统设置页：删除「当前环境」控件与统计卡；「代理调用 Base URL」移动到「运行与通知」板块；新增「系统时区」Select（`Intl.supportedValuesOf('timeZone')` 全量 IANA，默认 Asia/Shanghai，选项展示 GMT 偏移形式）。
  - 仪表盘明细时间列改为按 `appMeta.timezone` 用 `Intl.DateTimeFormat(timeZone)` 格式化（其他页面的时间展示后续版本统一迁移）。
  - 系统概览页删除「环境」Badge；类型与 `appMeta` 默认值同步（删 environment、加 timezone）。
- 测试：系统设置用例同步（timezone 校验/回显，删 environment 断言）。

## Capabilities

### Modified

- `runtime-config`：应用运行时配置项扩展（timezone 加入、environment 移出下发/配置面）。
- 其余 spec 归属（系统设置表单/概览下发/仪表盘时间列）在 specs 阶段按 living specs 实际覆盖范围确定。

## Impact

- 无数据库迁移（配置存 SystemSetting key-value JSON）。
- 删除 `environment` 是对外行为变更：`/base/overview` 响应与设置表单不再含该字段；`settings.APP_ENV` 内部保留不受影响。
- 已知限制（记录于 design）：时间戳为服务器本地 naive 存储，前端按浏览器本地解析后以配置时区输出，服务器与浏览器时区不一致时存在偏移；本版本采用前端格式化方案，后端带偏移下发列为后续优化。
