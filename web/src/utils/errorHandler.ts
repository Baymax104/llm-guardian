/**
 * Error-handling utilities.
 * Handles common HTTP status codes and error messages while distinguishing error types explicitly.
 */

import { clearSession } from '@/utils/session'

// Error type enumeration.
export const ERROR_TYPES = {
    BUSINESS_ERROR: 'business_error',    // Business-logic error.
    NETWORK_ERROR: 'network_error',      // Network connectivity error.
    AUTH_ERROR: 'auth_error',            // Authentication or authorization error.
    SYSTEM_ERROR: 'system_error',        // System-level error.
} as const

export type ErrorType = (typeof ERROR_TYPES)[keyof typeof ERROR_TYPES]

// Common error mapping.
const ERROR_CODE_MAP: Record<number, string> = {
    400: '请求参数错误',
    401: '登录已过期，请重新登录',
    403: '没有权限访问',
    404: '请求的资源不存在',
    405: '请求方法不允许',
    408: '请求超时',
    422: '数据验证失败',
    429: '请求过于频繁，请稍后再试',
    500: '服务器内部错误',
    502: '网关错误',
    503: '服务暂不可用',
    504: '网关超时',
}

// Business error status codes. These usually keep a normal response shape.
const BUSINESS_ERROR_CODES = [400, 422, 409, 412]

// Authentication error status codes.
const AUTH_ERROR_CODES = [401, 403]

// System error status codes.
const SYSTEM_ERROR_CODES = [500, 502, 503, 504]

/** Minimal structural type for objects shaped like an Axios response. */
interface ResponseLike {
    status: number
    data?: {
        code?: unknown
        msg?: string
        message?: string
        detail?: string
    } & Record<string, unknown>
}

/** Minimal structural type for objects shaped like an Axios error. */
export interface ErrorLike {
    response?: ResponseLike
    [key: string]: unknown
}

/** Standardized error object shape. */
export interface StandardError {
    type: ErrorType
    message: string
    code: number
    data: unknown
    originalError: unknown
    timestamp: string
}

/**
 * Create a standardized error object.
 */
export const createStandardError = (
    type: ErrorType,
    message: string,
    code = 0,
    originalError: unknown = null,
    data: unknown = null
): StandardError => {
    return {
        type,
        message,
        code,
        data,
        originalError,
        timestamp: new Date().toISOString(),
    }
}

/**
 * Resolve the error type.
 */
export const getErrorType = (error: ErrorLike): ErrorType => {
    // Network error.
    if (!error.response) {
        return ERROR_TYPES.NETWORK_ERROR
    }

    const { status } = error.response

    // Authentication error.
    if (AUTH_ERROR_CODES.includes(status)) {
        return ERROR_TYPES.AUTH_ERROR
    }

    // Business error.
    if (BUSINESS_ERROR_CODES.includes(status)) {
        return ERROR_TYPES.BUSINESS_ERROR
    }

    // System error.
    if (SYSTEM_ERROR_CODES.includes(status)) {
        return ERROR_TYPES.SYSTEM_ERROR
    }

    // Treat other HTTP errors as business errors by default.
    return ERROR_TYPES.BUSINESS_ERROR
}

/**
 * Extract the error message from a response.
 */
export const extractErrorMessage = (response: ResponseLike | null | undefined, defaultMessage: string): string => {
    if (!response || !response.data) {
        return defaultMessage
    }

    const { data, status } = response

    // Prefer error messages returned by the backend.
    if (data.msg) return data.msg
    if (data.message) return data.message
    if (data.detail) return data.detail

    // Fall back to the common error mapping.
    return ERROR_CODE_MAP[status] || defaultMessage
}

/**
 * Handle authentication errors.
 * @returns Whether the auth error was handled.
 */
export const handleAuthError = (status: number): boolean => {
    if (status === 401) {
        clearSession()

        // Avoid redirecting repeatedly on the login page.
        if (window.location.pathname !== '/login') {
            window.location.href = '/login'
        }
        return true
    }
    return false
}

/**
 * Check whether the response represents business success.
 */
export const isBusinessSuccess = (response: ResponseLike): boolean => {
    // HTTP 200-299 is considered successful.
    if (response.status >= 200 && response.status < 300) {
        // Check the business status code when it exists.
        if (response.data && typeof response.data.code !== 'undefined') {
            const code = response.data.code as number
            return code === 200 || code === 0
        }
        return true
    }
    return false
}

/**
 * Check whether the response represents a business error.
 */
export const isBusinessError = (response: ResponseLike): boolean => {
    // Business errors can come from HTTP status codes or from business status codes in the payload.
    if (BUSINESS_ERROR_CODES.includes(response.status)) {
        return true
    }

    // Check the business status code.
    if (response.data && typeof response.data.code !== 'undefined') {
        const code = response.data.code as number
        return code !== 200 && code !== 0
    }

    return false
}

/**
 * Parse an error object into a standardized error.
 */
export const parseError = (error: unknown, defaultMessage = '操作失败，请重试'): StandardError => {
    const errorLike = error as ErrorLike
    const errorType = getErrorType(errorLike)

    switch (errorType) {
        case ERROR_TYPES.NETWORK_ERROR:
            return createStandardError(
                ERROR_TYPES.NETWORK_ERROR,
                '网络连接失败，请检查网络设置',
                0,
                errorLike
            )

        case ERROR_TYPES.AUTH_ERROR: {
            const authMessage = extractErrorMessage(errorLike.response, '认证失败')
            return createStandardError(
                ERROR_TYPES.AUTH_ERROR,
                authMessage,
                errorLike.response!.status,
                errorLike
            )
        }

        case ERROR_TYPES.BUSINESS_ERROR: {
            const businessMessage = extractErrorMessage(errorLike.response, defaultMessage)
            return createStandardError(
                ERROR_TYPES.BUSINESS_ERROR,
                businessMessage,
                errorLike.response!.status,
                errorLike,
                errorLike.response!.data
            )
        }

        case ERROR_TYPES.SYSTEM_ERROR: {
            const systemMessage = extractErrorMessage(errorLike.response, '系统错误，请稍后重试')
            return createStandardError(
                ERROR_TYPES.SYSTEM_ERROR,
                systemMessage,
                errorLike.response!.status,
                errorLike
            )
        }

        default:
            return createStandardError(
                ERROR_TYPES.BUSINESS_ERROR,
                defaultMessage,
                (errorLike.response?.status as number) || 0,
                errorLike
            )
    }
}

type ErrorHandler = (error: StandardError) => unknown

/**
 * Global error-handler configuration.
 */
class GlobalErrorHandler {
    private handlers: Map<string, ErrorHandler> = new Map()
    private defaultHandler: ErrorHandler | null = null

    /**
     * Register an error handler.
     */
    register(errorType: string, handler: ErrorHandler): void {
        this.handlers.set(errorType, handler)
    }

    /**
     * Set the default error handler.
     */
    setDefault(handler: ErrorHandler): void {
        this.defaultHandler = handler
    }

    /**
     * Handle an error.
     */
    handle(error: StandardError, customHandler: ErrorHandler | null = null): unknown {
        // Prefer a custom handler when provided.
        if (customHandler && typeof customHandler === 'function') {
            return customHandler(error)
        }

        // Use a registered type-specific handler.
        const typeHandler = this.handlers.get(error.type)
        if (typeHandler) {
            return typeHandler(error)
        }

        // Fall back to the default handler.
        if (this.defaultHandler) {
            return this.defaultHandler(error)
        }

        // Final fallback behavior.
        console.error('Unhandled error:', error)
        return error
    }
}

// Export the global error-handler instance.
export const globalErrorHandler = new GlobalErrorHandler()
