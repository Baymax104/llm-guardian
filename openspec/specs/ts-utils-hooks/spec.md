# ts-utils-hooks Specification

## Purpose
TBD - created by archiving change migrate-ts-utils-hooks. Update Purpose after archive.
## Requirements
### Requirement: 工具函数类型化

`web/src/lib/utils.ts`、`web/src/utils/{appMeta,avatar,permission,passwordStrength,loginPageImageLayout}.ts` SHALL 以 strict 兼容签名导出原函数，DTO 入参 SHALL 复用 `types/api.ts` 既有类型。

#### Scenario: cn 签名

- **WHEN** 检查 `lib/utils.ts`
- **THEN** `cn(...inputs: ClassValue[]): string`

#### Scenario: 权限工具签名

- **WHEN** 检查 `utils/permission.ts`
- **THEN** `flattenMenuPaths(menus?: MenuItem[]): Set<string>`、`canAccessPath(path: string, menus?): boolean`、`findFirstAccessiblePath(menus?): string`

#### Scenario: 密码强度类型

- **WHEN** 检查 `utils/passwordStrength.ts`
- **THEN** `checkPasswordStrength` 返回 `PasswordStrengthResult`，`level` 为 `'weak' | 'medium' | 'strong'` 联合

### Requirement: hooks 类型化

`web/src/hooks/{use-mobile,useAppMeta,usePasswordPolicy,useErrorHandler}.ts` SHALL 通过 strict 检查，状态与返回值 SHALL 有精确类型。

#### Scenario: useAppMeta 状态类型

- **WHEN** 调用 `useAppMeta()`
- **THEN** 返回类型为 `ApplicationSettings`

#### Scenario: useErrorHandler 签名

- **WHEN** 调用 `handleError(error, defaultMessage?, customHandler?)`
- **THEN** 参数类型为 `ErrorLike` / `string` / `((e: StandardError) => unknown) | null`，返回 `StandardError`

### Requirement: 运行时零改动

本变更 SHALL NOT 改变任何函数的运行时行为。

#### Scenario: 行为等价

- **WHEN** 对比迁移前后同输入的函数输出
- **THEN** 完全一致（纯类型标注与文件后缀变更）

