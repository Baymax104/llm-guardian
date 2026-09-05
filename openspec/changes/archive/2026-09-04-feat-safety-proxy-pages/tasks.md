# Tasks: feat-safety-proxy-pages

## 1. 代理管理页

- [x] 1.1 `web/src/pages/Proxies/index.tsx` 覆写：列表（状态 Switch/名称/调用标识 mono+复制/提供商徽标/模型 ID mono/规则数 badge/更新时间/操作）+ Skeleton 加载态 + 空态
- [x] 1.2 新建/编辑弹窗：六字段表单 + 客户端校验（名称/调用标识正则/模型ID/自定义 URL）+ 提供商联动 base_url + 编辑时 API Key 留空不变
- [x] 1.3 接入信息弹窗：端点/model/鉴权/curl 示例 + 复制
- [x] 1.4 规则绑定抽屉：门控图示 + 输入/输出分组 checkbox + 停用灰显 + 保存
- [x] 1.5 删除确认（解绑 N 条提示）+ 启停 Switch 即时切换

## 2. API Key 页

- [x] 2.1 `web/src/pages/ApiKeys/index.tsx` 覆写：列表（名称/掩码 mono/创建时间/删除）+ 空态
- [x] 2.2 新建弹窗（仅名称）→ 一次性展示态（完整 key+复制+警示，仅确认按钮可关）

## 3. 验证

- [x] 3.1 三绿：pnpm typecheck / lint / build（typecheck 0 错 / lint 0 错 / build 535ms 通过）
- [ ] 3.2 agent-browser 冒烟（与步骤 3 合并执行：菜单/路由/两页交互无 console error）

## 实施注记

- 契约补齐：`ProxyCreatePayload` 增加 `upstream_api_key?: string`（新建必填、编辑留空不传）；mock 层 `StoredProxy` 存储密钥但 `listProxies` 永不回显（clone 后 delete），`updateProxy` 空值保持原密钥。
- 新增共享资产：`components/ProviderBadge.tsx`（提供商缩写徽标）、`constants/safetyRuleMeta.ts` + `components/RuleTypeBadge.tsx`（规则类型/判定对象 badge，步骤 3 规则页复用）。
- 绑定抽屉入口：表格「规则数」badge 可点击（title=管理规则绑定）；抽屉宽 sm:max-w-md，含守门链路图示（纯 flex 实现，支持换行）。
- 一次性展示态弹窗拦截 onPointerDownOutside，仅「我已保存，关闭」可关闭。
- 3.2 冒烟延后至步骤 3 页面完成后统一执行。
