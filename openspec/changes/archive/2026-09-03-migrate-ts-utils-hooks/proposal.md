# Proposal: migrate-ts-utils-hooks

## Why

工具函数与 hooks 是组件/页面层的直接依赖（`cn`、权限判断、密码策略、app 元数据、错误处理 hook 等）。API 层类型化（migrate-ts-api-layer）完成后，此层可立即消费 `types/api.ts` 的 DTO，为组件/页面迁移扫清外围依赖，使其迁移时只剩纯 UI 类型工作。

## What Changes

1. `web/src/lib/utils.js → utils.ts`：`cn(...inputs: ClassValue[])`。
2. `web/src/utils/appMeta.js → appMeta.ts`：`defaultAppMeta: ApplicationSettings`，`dispatchAppMetaUpdated(payload?: Partial<ApplicationSettings>)`。
3. `web/src/utils/avatar.js → avatar.ts`：`resolveAvatarUrl(avatar?: string | null): string`。
4. `web/src/utils/permission.js → permission.ts`：菜单参数 `MenuItem[]`，返回 `Set<string>` / `boolean` / `string`。
5. `web/src/utils/passwordStrength.js → passwordStrength.ts`：`Partial<PasswordPolicy>` 入参，新增 `PasswordCheck` / `PasswordStrengthResult` 类型；`level` 收窄为 `'weak' | 'medium' | 'strong'`。
6. `web/src/utils/loginPageImageLayout.js → loginPageImageLayout.ts`：`LoginPageImageTransform` / `LoginPageImageLayout` / 布局入参接口；repeat 样式返回 `CSSProperties`。
7. `web/src/hooks/use-mobile.js → use-mobile.ts`：`useState<boolean | undefined>`。
8. `web/src/hooks/useAppMeta.js → useAppMeta.ts`：状态 `ApplicationSettings`，事件经 `CustomEvent<Partial<ApplicationSettings>>` 收窄。
9. `web/src/hooks/usePasswordPolicy.js → usePasswordPolicy.ts`：状态 `PasswordPolicy`。
10. `web/src/hooks/useErrorHandler.js → useErrorHandler.ts`：去重 Map、`MessageOptions`、`ToastType` 联合与 sonner 调用类型化；`handleError` 族签名 `(error: ErrorLike, defaultMessage?, customHandler?) => StandardError`。

### Non-Goals

- 不迁移组件/页面（下一步）
- 不改任何函数的运行时行为（纯类型标注 + 文件后缀）
- 不重构 useErrorHandler 的 switch 结构（保持逐行平移原则）

## Impact

- **重命名+类型化**：上列 10 个文件（7 个 js → ts，hooks 不涉及 jsx）
- **零改动**：消费者（组件/页面仍为 jsx）；API 层与 types（仅消费）
- **风险**：低——全部为纯函数/浅层 hook，无网络副作用形状变化；三绿验收
