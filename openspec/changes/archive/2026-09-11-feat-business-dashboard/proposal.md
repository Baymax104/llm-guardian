# Proposal: feat-business-dashboard

## Why

需求 1.2（docs/需求文档1.2.md）：以可视化图表展示代理调用、规则命中等业务统计数据。当前缺口：

1. 无调用明细数据——1.0 明确「不做统计落库」，网关调用不留痕，统计无从谈起。
2. 现一级「工作台」展示用户/角色等管理员信息，非业务信息，普通用户看到的首页与其无关。

## What Changes

- **后端**
  - 新增 `call_log` 明细表（Aerich 迁移）：user FK + 代理/规则/密钥名称快照（不建业务 FK，删除不影响历史）、stream、outcome（success/blocked/upstream_error）、blocked_rule_name、duration_ms、created_at。仅存元数据，不存消息体。
  - 网关埋点：`handle_request` 与流式转发出口记录（已鉴权且定位到代理的请求才落库；401/404/400 不记录）；异步 fire-and-forget，不阻塞转发链路。
  - 聚合 API：`GET /dashboard/stats?range=24h|7d|30d`（KPI 3 项 + 时序分桶 + 按代理/按规则 Top N）、`GET /dashboard/logs`（cursor 分页明细）；严格当前用户隔离（超管亦仅自己）。
  - 菜单：新增「仪表盘」一级第一（全员）；工作台移入「系统管理」改名「系统概览」（仅管理员，保留 /dashboard 路径书签兼容）；普通用户默认菜单路径同步调整。
- **前端**
  - 新建仪表盘页（路由 `/`，一级菜单第一）：KPI 3 卡（总请求数、拦截数+拦截率、平均耗时）+ 趋势图（请求/拦截双序列，24h 按小时、7d/30d 按日分桶）+ 分布 2 卡（按代理 Top N 请求数、按规则 Top N 命中数）+ 最近调用明细表（cursor 分页）；时间范围 segmented（24 小时/7 天/30 天，默认 7 天）；空数据态引导。
  - 复用 recharts + shadcn chart + 现有 Dashboard 页骨架风格。
- **不做**（已澄清）：上游错误数与 token 消耗统计（上游错误仅作明细状态枚举）；90 天定期清理（需求已记录，本版本不实现）。

## Capabilities

### Added

- `dashboard`：调用明细埋点、统计口径、聚合与明细 API、用户隔离、菜单与页面布局。

## Impact

- 依赖变更：无新增（前后端均为既有依赖）。
- 数据库：新增 call_log 表（一条 Aerich 迁移；注意既有 MODELS_STATE 差异需手写迁移的先例）。
- 路由：新增 /dashboard/stats、/dashboard/logs（v1 下挂载）；/ 根路由指向新页（现指向工作台）。
- 权限：两个新端点仅 get_current_user（用户级），普通用户菜单加入仪表盘。
- 风险：网关热路径埋点须异步且吞异常（统计失败不影响转发）；时序分桶时区按存储值处理（展示层本地时间惯例不变）。
