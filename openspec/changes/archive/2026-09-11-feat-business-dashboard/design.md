# Design: feat-business-dashboard

## Context

- 网关链路：`proxy_gateway_service.authenticate → locate_proxy → check_rules → handle_request / open_stream+stream_relay`；`/proxy/v1/chat/completions` 被 HttpAuditLogMiddleware 排除（审计不记业务调用）。
- 菜单：`navigation.py` BASE_MENU_TREE（第一项工作台 /dashboard）+ DEFAULT_ROLE_MENU_PATHS（普通用户含 /dashboard 与 6 个安全路径）。
- 前端路由：`/` 根路由经 PermissionRoute requiredPath="/dashboard" 指向工作台；recharts 3.8.0 + `components/ui/chart.tsx`（shadcn chart）齐备；现 Dashboard 页有完整骨架风格（KPI 卡 grid + 趋势 Card h-80 + 分布 Card + 表格 Card + DashboardSkeleton）。
- 分页先例：AuditLog cursor 分页（cursorHistory + next_cursor/has_more）。
- 1_20260909120000 迁移为手写（aerich migrate 因 MODELS_STATE 差异误判 NotSupportError 的先例）。

## Goals / Non-Goals

- Goals：业务调用明细落库；KPI/趋势/分布/明细四级统计视图；用户隔离；菜单与首页重构。
- Non-Goals：token/成本统计、上游错误进 KPI、90 天定期清理（后续版本）、消息体留存、全局（跨用户）视图。

## Decisions

### D1. call_log 模型：名称快照而非业务 FK

```python
class CallLog(TimestampMixin, Model):
    user = FK(User, on_delete=CASCADE)          # 隔离查询主键
    proxy_id = BigIntField()                     # 快照，不约束
    proxy_name = CharField(255)
    api_key_id = BigIntField(null=True)
    stream = BoolField(default=False)
    outcome = CharEnumField(CallOutcome)         # success / blocked / upstream_error
    blocked_rule_id = BigIntField(null=True)     # 首条违规规则
    blocked_rule_name = CharField(255, null=True)
    duration_ms = IntField(default=0)
```

理由：统计日志表的生命周期应独立于业务实体——删除代理/规则/密钥不抹掉历史统计（LiteLLM SpendLogs 同款取舍）；user FK 保留以保证隔离与级联清理主体。明细展示仅需名称，无需 join。

### D2. 埋点：网关出口 fire-and-forget

`asyncio.create_task(call_log_repository.create(...))` + 包裹 try/except 吞异常记 warning。触发点：
- `handle_request`：输入违规（返回错误前）、上游错误（透传后）、成功返回后。
- 流式路由：`stream_relay` 生成器 finally 段（自然结束/违规 break/异常均落一条；duration 记到中断点，非违规中断 outcome=success）。
- 计时：请求进入 handle_request/open_stream 起点记 `time.monotonic()`，出口算差。
- 401/404/400（未鉴权或未定位到代理）不落库。

不引入消息队列/后台协程——SQLite 单写一条 <1ms 且 fire-and-forget 已与转发解耦。

### D3. 聚合 API 与统计口径

`GET /api/v1/dashboard/stats?range=24h|7d|30d`（默认 7d，非法值 422）：

```
{ kpi: { total, blocked, blocked_rate, avg_duration_ms },
  trend: [{ bucket_start, bucket_label, requests, blocked }],   # 24h→24 桶按小时；7d/30d 按日
  proxy_top: [{ proxy_name, requests, blocked }],               # Top 10 按请求数
  rule_top: [{ rule_name, blocked }] }                          # Top 10 按命中数
```

- 口径：blocked_rate = blocked/total；avg_duration 对全部 outcome 取平均（上游错误也耗时，计入平均但不单独展示）。
- 分桶：Python 侧按 created_at 存储值分桶（datetime.now() 同基准）；空桶补零。
- `GET /api/v1/dashboard/logs?page_size=20&cursor=`：cursor 分页（audit 同款），按 created_at 倒序，字段含时间/代理/流式/状态/命中规则/耗时。
- 两端点 `get_current_user` 过滤 `user_id`，不挂 require_permission。

### D4. 菜单与路由重构

- navigation.py：BASE_MENU_TREE 头部插入「仪表盘」（/，iconify `material-symbols:dashboard` 或类似，component `/`）；工作台项移入「系统管理」组改名「系统概览」（路径 /dashboard 不变）。
- DEFAULT_ROLE_MENU_PATHS：普通用户移除 /dashboard、加入 /（bootstrap 幂等并入，存量角色重新登录生效——沿用安全模块 seeding 先例）。
- 前端 router：`/` 的 PermissionRoute requiredPath 改 `/`（新 Home 页）；/dashboard 保留指向原工作台组件（标题改「系统概览」）。
- 工作台数据接口 /base/overview 不动（系统概览继续用）。

### D5. 前端页面结构（复用 Dashboard 骨架）

```
筛选条（时间范围 segmented：24 小时 / 7 天 / 30 天，默认 7 天）
KPI 卡 ×3（总请求数 / 拦截数+拦截率 / 平均耗时）
趋势 Card（ComposedChart：请求量 Bar + 拦截量 Bar/Line，h-80）
分布 Card ×2（横向进度条列表：按代理 Top 10 / 按规则 Top 10）
明细 Card（表格 + 「加载更多」cursor 分页）
```

- 空数据态：KPI 显示 0，图表空态文案 + 「去创建代理」链接（/proxies）。
- DashboardSkeleton 同款骨架；状态枚举 Badge：success 绿/已拦截 红/上游错误 黄。
- api/index.ts 新增 dashboards 域；types/api.ts 补 DashboardStats/CallLogItem 等类型。

## Risks / Trade-offs

- fire-and-forget 丢日志风险（进程崩溃窗口）：可接受——统计非记账，最终一致。
- 明细表膨胀：90 天清理已决策本期不做；表量级按当前单机自用规模无碍。
- 时区：分桶按存储值，与展示层既有本地时间惯例一致；若未来跨时区部署再统一 UTC。

## Migration Plan

1. 手写 Aerich 迁移建 call_log（参照 1_20260909120000 先例：Migrate.build_migration_file_text + create_table）。
2. bootstrap 后菜单自动并入（存量普通用户重新登录可见仪表盘）。

## Open Questions

无（口径均已澄清，见 docs/需求文档1.2.md）。

## 实施修订（实现后同步）

1. **趋势分桶 aware/naive 归一化（D3 修订）**：实测发现 DB 读出的 `created_at` 带 tzinfo（Tortoise timezone 配置返回 aware datetime），而桶键由 naive `datetime.now()` 生成——aware 行键与 naive 桶键在 dict 中永不相等，导致三个 range 的趋势全 0（KPI 走 SQL 过滤、Top 分布不按时间落桶，均不受影响，故冒烟未暴露）。修复：`build_trend` 落桶前经 `_as_naive_local()`（aware 时 `astimezone().replace(tzinfo=None)`）归一化；单测补 aware 行用例（Windows 无 tzdata，用 `datetime.now().astimezone()` 构造而非 ZoneInfo）。教训：时间分桶纯函数单测必须覆盖 DB 真实返回形态（aware），仅 mock naive 会漏此类 bug。
2. **管理员角色菜单补齐（D4 修订）**：bootstrap seeding 发现管理员角色 `menu_paths` 首次创建后不跟随 DEFAULT 更新，缺新 '/' 叶子——`sync_default_role_permissions` 加管理员分支幂等并入 '/'（超管不受影响，但被赋管理员角色的普通账号会缺仪表盘）。
