# Tasks: migrate-ts-utils-hooks

## 1. utils 迁移（6 文件）

- [x] 1.1 `lib/utils.js → utils.ts`（cn: ClassValue[]）
- [x] 1.2 `utils/appMeta.js → appMeta.ts`（defaultAppMeta: ApplicationSettings）
- [x] 1.3 `utils/avatar.js → avatar.ts`
- [x] 1.4 `utils/permission.js → permission.ts`（MenuItem[] 入参）
- [x] 1.5 `utils/passwordStrength.js → passwordStrength.ts`（PasswordCheck / PasswordStrengthResult）
- [x] 1.6 `utils/loginPageImageLayout.js → loginPageImageLayout.ts`（Transform / Layout / CSSProperties）

## 2. hooks 迁移（4 文件）

- [x] 2.1 `hooks/use-mobile.js → use-mobile.ts`
- [x] 2.2 `hooks/useAppMeta.js → useAppMeta.ts`（ApplicationSettings + CustomEvent 收窄）
- [x] 2.3 `hooks/usePasswordPolicy.js → usePasswordPolicy.ts`（PasswordPolicy 状态）
- [x] 2.4 `hooks/useErrorHandler.js → useErrorHandler.ts`（ToastType / MessageOptions / StandardError 签名）

## 3. 验证

- [x] 3.1 `pnpm lint` 全绿
- [x] 3.2 `pnpm typecheck` 零报错
- [x] 3.3 `pnpm build` 成功

## 实施注记

- 10 个文件均为纯类型标注 + 后缀变更，运行时逐行平移，原 `.js` 已删除。
- `passwordStrength.ts` 导出 `PasswordPolicyInput = Partial<PasswordPolicy>`、`PasswordCheck`、`PasswordStrengthLevel`、`PasswordStrengthResult`；`DEFAULT_PASSWORD_POLICY: PasswordPolicy`。
- `loginPageImageLayout.ts` 导出 `LoginPageImageTransform`、`LoginPageImageLayout`；`buildLoginPageImageRepeatStyle` 返回 `CSSProperties`；`LOGIN_PAGE_IMAGE_DEFAULT_TRANSFORM` 经 `as LoginPageImageTransform` 收窄（Object.freeze 保持不变）。
- `useAppMeta.ts` 事件监听器签名收窄为 `(event: Event)`，内部 `(event as CustomEvent<Partial<ApplicationSettings>>).detail` 取值；`use-mobile.ts` 状态类型 `boolean | undefined`。
- `useErrorHandler.ts` 新增局部类型 `ToastType`、`MessageOptions`、`MessageOpenOptions`、`CustomErrorHandler`；`messageShownAt: Map<string | number, number>`；三处 `return customHandler(standardError)` 以 `as StandardError` 断言收窄（沿用 api 层既定断言模式，运行时不变）。
- 验证结果：`pnpm typecheck` 0 错、`pnpm lint` 0 错、`pnpm build` 成功（396ms）。
