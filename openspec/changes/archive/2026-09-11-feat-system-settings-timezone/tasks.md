# Tasks: feat-system-settings-timezone

## 1. 后端

- [x] 1.1 `app/schemas/runtime_config.py` `ApplicationRuntimeSettings` 加 `timezone: str = "Asia/Shanghai"`；`app/schemas/system_settings.py` 应用组加 `timezone` 文本字段（trim+非空校验）、删 `environment` 字段；确认 multipart 路由 `APPLICATION_TEXT_FIELDS` 加 `timezone`、移除 `environment`（若在列表中）
- [x] 1.2 `app/services/system_setting_service.py` 应用设置回显删 environment、含 timezone；`app/services/overview_service.py` system 组删 environment 键（`settings.APP_ENV` 与 application.py 内部用途保留）
- [x] 1.3 `app/tests/test_system_settings.py` 同步：timezone 用例（保存/回显/app_meta 下发/空值拒绝）、删 environment 断言（原 :41 处）；`uv run python -m pytest app/tests` 全绿

## 2. 前端

- [x] 2.1 `web/src/types/api.ts`：AppMeta/ApplicationSettings 删 environment、加 timezone；`web/src/utils/appMeta.ts` 默认值加 timezone 删 environment
- [x] 2.2 `web/src/pages/SystemSettings/index.tsx`：「运行与通知」板块删除当前环境控件（773-776）与统计卡（652）、FormValues/默认值/回填/useEffect deps/FormData append 六处同步；「代理调用 Base URL」Field 从应用标识板块移至运行与通知板块；新增「系统时区」Select（`Intl.supportedValuesOf('timeZone')`，选项展示 GMT 偏移，受控+FormData append）
- [x] 2.3 `web/src/pages/Dashboard/index.tsx` 删顶部「环境」Badge（466/467/522 及 environmentVariant）；`web/src/pages/Home/index.tsx` formatDateTime 改按 `appMeta.timezone` 的 `Intl.DateTimeFormat` 输出
- [x] 2.4 `pnpm lint`（0 error）+ `pnpm build` 通过

## 3. 验证

- [x] 3.1 playwright：设置页板块布局（运行与通知含 Base URL+系统时区、无当前环境；应用标识无 Base URL）；切时区保存后仪表盘明细时间列变化；系统概览页无环境 Badge；console 0 error
- [x] 3.2 `openspec validate feat-system-settings-timezone` 通过；清理进程与临时产物
