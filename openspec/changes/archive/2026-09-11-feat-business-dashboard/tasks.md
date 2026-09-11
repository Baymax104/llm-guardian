# Tasks: feat-business-dashboard

## 1. 后端：模型与埋点

- [x] 1.1 `app/models/enums.py` 加 `CallOutcome(success/blocked/upstream_error)`；新增 `app/models/call_log.py`（user FK CASCADE + proxy_id/proxy_name/api_key_id/stream/outcome/blocked_rule_id/blocked_rule_name/duration_ms + TimestampMixin）；`models/__init__.py` 注册
- [x] 1.2 手写 Aerich 迁移建 call_log 表（参照 1_20260909120000 先例），`db upgrade` 验证
- [x] 1.3 `app/repositories/call_log_repository.py`（add_log/list_page cursor 分页/stats_kpi/list_between 应用侧聚合）
- [x] 1.4 `app/services/proxy_gateway_service.py` 埋点：handle_request 三出口 + 流式 stream_relay finally；`asyncio.create_task` fire-and-forget + 吞异常 warning；time.monotonic 计时；仅已定位代理的请求记录
- [x] 1.5 `app/services/dashboard_service.py`：range 解析（24h/7d/30d，默认 7d，非法 422）、KPI 计算、分桶补零、Top 10 聚合；单测（分桶边界/空桶/TopN/隔离/口径：上游错误计入 total 与 avg_duration 不进 blocked）——`app/tests/test_dashboard_service.py` 7 用例

## 2. 后端：API 与菜单

- [x] 2.1 `app/schemas/dashboard.py` + `app/api/v1/dashboard/`（GET stats、GET logs，get_current_user，cursor 分页）+ v1 挂载 + container Singleton 注册 + wiring
- [x] 2.2 `navigation.py`：BASE_MENU_TREE 头部插入仪表盘（/，一级第一）；工作台移入系统管理改名「系统概览」；DEFAULT_ROLE_MENU_PATHS 普通用户移除 /dashboard 加入 `/`；seeding 幂等修正存量角色
- [x] 2.3 单测：dashboard 路由/service（mock repository）；菜单下发断言更新；`uv run python -m pytest app/tests` 全绿
- [x] 2.4 OpenAPI 导出验证两新端点；`uv run python -m app db upgrade` 幂等验证

## 3. 前端：页面与路由

- [x] 3.1 `types/api.ts` 补 DashboardStats/ProxyTopItem/RuleTopItem/TrendBucket/CallLogItem 类型；`api/index.ts` 加 dashboards 域（getStats/getLogs）
- [x] 3.2 新建 `web/src/pages/Home/`（仪表盘）：时间范围 segmented + KPI 三卡 + ComposedChart 双序列趋势 + 两分布卡 + 明细表（cursor 加载更多）+ 空态引导 + DashboardSkeleton 同款骨架；复用 chart.tsx
- [x] 3.3 路由与菜单调整：`/` PermissionRoute requiredPath 改 `/` 指向 Home；/dashboard 保留指向原工作台组件（页内标题改「系统概览」）；router 相关 import 更新
- [x] 3.4 `pnpm lint`（0 error）与 `pnpm build` 通过

## 4. 验证与收尾

- [x] 4.1 后端起服务：usermenu 断言（仪表盘第一、系统概览在系统管理组）；/dashboard/stats 空数据形状；/dashboard/logs 分页
- [x] 4.2 playwright 冒烟：登录普通流程 → 仪表盘默认 7 天空态 → 调网关产生 blocked 与 success 记录（真实请求）→ 刷新仪表盘 KPI/趋势/分布/明细出现正确数值 → 切 24 小时 → 明细加载更多 → 深色主题 → console 0 error
- [x] 4.3 存量角色菜单：bootstrap 重跑后普通用户重新登录菜单正确（无 /dashboard 有 /）
- [x] 4.4 `openspec validate feat-business-dashboard`；清理进程与临时产物
