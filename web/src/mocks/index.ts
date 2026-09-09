import type { ApiEnvelope } from '@/types/api'

/**
 * 安全模块 mock 总开关。
 *
 * false —— proxies/apiKeys/safetyRules/safetyModels 命名空间走真实后端请求，
 *          菜单由后端 /base/usermenu 下发「模型代理」「安全规则」分组。
 * true  —— 恢复本地 mock 层（localStorage 持久化 + 菜单注入），作为开发后门。
 */
export const MOCK_SAFETY_ENABLED = false

/** 模拟网络延迟（200–400ms），保证加载态可见 */
export const delay = (ms = 200 + Math.random() * 200): Promise<void> =>
  new Promise((resolve) => {
    setTimeout(resolve, ms)
  })

/** 成功信封 */
export const ok = <T>(data: T, msg = 'ok'): ApiEnvelope<T> => ({ code: 200, msg, data })

/**
 * 业务失败（如 409 冲突）。
 *
 * 忠实模拟 axios 响应拦截器语义：code !== 200/0 时构造携带 response 的
 * Error 并 reject，让页面统一走 catch(error) -> handleError 分支，
 * parseError 从 error.response.data 读取后端 msg。
 */
export const fail = <T = unknown>(code: number, msg: string): Promise<T> => {
    const envelope = { code, msg, data: null }
    const error = new Error('Business Error') as Error & {
        response: { status: number; data: typeof envelope }
    }
    error.response = { status: 200, data: envelope }
    return Promise.reject(error)
}

export { injectSafetyMenu } from './menu'
export {
  mockApiKeysApi,
  mockProxiesApi,
  mockSafetyModelsApi,
  mockSafetyRulesApi,
  resetMockDb,
} from './db'
