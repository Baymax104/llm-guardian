# dashboard Specification

## Purpose
TBD - created by archiving change feat-business-dashboard. Update Purpose after archive.
## Requirements
### Requirement: 调用明细落库

网关 SHALL 为「已通过鉴权且定位到代理」的调用请求异步记录明细（fire-and-forget，统计失败不影响转发链路）；鉴权失败（401）、代理不存在或停用（404/400）SHALL NOT 落库。明细 SHALL 仅存元数据（用户、代理名称快照、是否流式、结果、首条违规规则名称快照、耗时毫秒、时间），SHALL NOT 存消息体。代理/规则/密钥删除 SHALL NOT 影响历史明细。

#### Scenario: 记录成功调用

- **WHEN** 非流式请求经审核通过并转发上游成功返回
- **THEN** 落库一条 outcome=success 的明细，duration_ms 为网关处理耗时

#### Scenario: 记录拦截调用

- **WHEN** 输入审核违规，请求被拦截未达上游
- **THEN** 落库一条 outcome=blocked 的明细，含首条违规规则 id 与名称快照

#### Scenario: 记录上游错误

- **WHEN** 上游返回 4xx/5xx 被透传
- **THEN** 落库一条 outcome=upstream_error 的明细

#### Scenario: 流式中断

- **WHEN** 流式转发中客户端断连（非违规中断）
- **THEN** 落库 outcome=success 的明细，耗时记录到中断点

#### Scenario: 未进入链路不落库

- **WHEN** 请求鉴权失败或 model 未匹配到启用代理
- **THEN** 不产生明细记录

### Requirement: 统计聚合 API

`GET /api/v1/dashboard/stats?range=24h|7d|30d`（默认 7d）SHALL 返回当前用户在时间范围内的 KPI（总请求数、拦截数、拦截率、平均耗时毫秒）、时序分桶（24h 按小时 24 桶、7d/30d 按日，空桶补零，含 requests 与 blocked 两序列）、按代理 Top 10（请求数排序，含拦截数）与按规则 Top 10（命中数排序）。KPI 与趋势 SHALL NOT 统计上游错误数与 token 消耗。

#### Scenario: 7 天范围分桶

- **WHEN** range=7d
- **THEN** trend 含 7 个日桶，每桶为该日请求数与拦截数

#### Scenario: 用户隔离

- **WHEN** 用户 A 请求 stats，而库中存在用户 B 的调用明细
- **THEN** 返回数据仅含用户 A 的明细（超级管理员亦仅自己的数据）

### Requirement: 调用明细分页 API

`GET /api/v1/dashboard/logs` SHALL 以 cursor 分页（默认 page_size=20）按时间倒序返回当前用户的调用明细（时间、代理名称、是否流式、结果、命中规则、耗时）。

#### Scenario: 翻页

- **WHEN** 明细超过一页且携带首次响应的 next_cursor 请求
- **THEN** 返回下一页明细与新的 next_cursor；无更多数据时 has_more=false

### Requirement: 仪表盘菜单与首页

后端菜单 SHALL 向所有登录用户下发一级「仪表盘」（路径 `/`，排序第一）；「工作台」SHALL 移入「系统管理」分组改名「系统概览」（路径保持 /dashboard，仅管理员可见）。前端 `/` 根路由 SHALL 渲染仪表盘页，普通用户默认菜单路径 SHALL 以幂等方式移除 /dashboard 并加入 `/`。

#### Scenario: 菜单结构

- **WHEN** 任一登录用户请求 `/base/usermenu`
- **THEN** 菜单首项为「仪表盘」（/），「系统管理」组内含「系统概览」（/dashboard）

#### Scenario: 存量普通用户补齐

- **WHEN** bootstrap 执行时普通用户角色 menu_paths 仍含 /dashboard 或缺 `/`
- **THEN** 幂等修正（移除 /dashboard、并入 `/`），重新登录后生效

### Requirement: 仪表盘页面布局

仪表盘页 SHALL 含：时间范围切换（24 小时/7 天/30 天，默认 7 天）；KPI 三卡（总请求数、拦截数+拦截率、平均耗时）；请求量与拦截量双序列趋势图；按代理与按规则两张 Top 10 分布卡；最近调用明细表（cursor 加载更多，状态含 success/blocked/upstream_error 三态展示）。无数据时 SHALL 展示空态与「去创建代理」引导。

#### Scenario: 切换时间范围

- **WHEN** 点击「24 小时」
- **THEN** KPI、趋势、分布与明细按近 24 小时口径刷新（趋势按小时分桶）

#### Scenario: 空数据态

- **WHEN** 当前用户无任何调用明细
- **THEN** KPI 显示 0、图表区展示空态文案与「去创建代理」引导链接

