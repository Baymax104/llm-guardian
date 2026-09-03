# Design: migrate-ts-utils-hooks

## Context

上一步（migrate-ts-api-layer）已提供 `types/api.ts` 全量 DTO 与类型化的 `@/api`。本层 10 个文件均为纯函数或浅层状态 hook，无复杂泛型需求，重点是让类型流从 API 层无缝穿过 hooks 到达组件边界。

## Goals

- 全部 utils/hooks 通过 strict 检查
- 消费 `types/api.ts` 既有类型，不重复定义 DTO
- 运行时零改动

## Non-Goals

- 组件/页面迁移；行为重构

## Decisions

### D1: 类型流向（不重复定义）

- `appMeta.ts` 的 `defaultAppMeta` 直接标注 `ApplicationSettings`（字段完整覆盖）；
- `useAppMeta` 状态类型 `ApplicationSettings`，`CustomEvent` 监听器收窄 `event.detail` 为 `Partial<ApplicationSettings>`（原生 `addEventListener('x', handler)` 的 event 是 `Event`，需 `as CustomEvent<...>` 断言——与 js 运行时行为一致，仅静态收窄）；
- `usePasswordPolicy` 状态 `PasswordPolicy`，合并语义 `...current, ...response.data` 保持。

### D2: passwordStrength 局部类型

```ts
export type PasswordPolicyInput = Partial<PasswordPolicy>
export interface PasswordCheck { key: string; text: string }
export type PasswordStrengthLevel = 'weak' | 'medium' | 'strong'
export interface PasswordStrengthResult {
  score: number; level: PasswordStrengthLevel; levelText: string; color: string
  suggestions: string[]; passed: string[]; passedAll: boolean
}
```

`checkPasswordStrength` 返回值经字面量初始化自动满足 `PasswordStrengthResult`。

### D3: loginPageImageLayout 布局类型

```ts
export interface LoginPageImageTransform { zoom: number; positionX: number; positionY: number }
export interface LoginPageImageLayout { width: number; height: number; x: number; y: number; availableX: number; availableY: number }
```

- `getLoginPageImageLayout(...): LoginPageImageLayout | null`（无效尺寸/repeat 模式返回 null，与现状一致）。
- `buildLoginPageImageRepeatStyle(src: string, transform?: Partial<LoginPageImageTransform>): CSSProperties`。

### D4: useErrorHandler 的 sonner 类型

- `type ToastType = 'success' | 'warning' | 'info' | 'error' | 'loading'`；`message.open` 的入参 `{ type?: ToastType; content: React.ReactNode; key?: string | number; duration?: number }`。
- `toast[type]?.(...)` 改为先取函数再调用（类型收窄后等价，运行时同为可选调用语义）。
- 去重 Map：`Map<string, number>`；`MessageOptions = { key?: string | number; duration?: number; dedupeWindow?: number }`。
- `handleError` 族入参 `ErrorLike`（errorHandler.ts 已导出），返回 `StandardError`；`customHandler: ((error: StandardError) => unknown) | null`。

### D5: lib/utils

`cn(...inputs: ClassValue[])`——shadcn 官方 TSX 形态，`import { clsx, type ClassValue } from 'clsx'`。

## Risks / Trade-offs

- `useAppMeta` 的 CustomEvent 断言是唯一「as」点，其余全部为结构化标注；可接受。

## Migration Plan

单批原子落地；验收 = 三绿（lint / typecheck / build）。

## Open Questions

无。
