import { useCallback, useMemo } from 'react'
import { toast } from 'sonner'
import { parseError, globalErrorHandler, ERROR_TYPES } from '@/utils/errorHandler'
import type { StandardError } from '@/utils/errorHandler'

/** sonner 支持的消息类型。 */
type ToastType = 'success' | 'warning' | 'info' | 'error' | 'loading'

/** 消息展示选项（去重键、持续时间、去重窗口）。 */
interface MessageOptions {
    key?: string | number
    duration?: number
    dedupeWindow?: number
}

/** `message.open` 的参数。 */
interface MessageOpenOptions {
    type?: ToastType
    content?: string
    key?: string | number
    duration?: number
}

/** 自定义错误处理器：接收标准化错误，返回任意结果。 */
type CustomErrorHandler = (error: StandardError) => unknown

const MESSAGE_DEDUPE_WINDOW_MS = 2000
const messageShownAt = new Map<string | number, number>()

/**
 * Error-handling hook.
 * Wraps sonner with unified notifications and error handling.
 * Supports custom error handlers and a global error handler.
 */
export const useErrorHandler = () => {
    const message = useMemo(() => ({
        open: ({ type = 'info', content, key, duration }: MessageOpenOptions) => toast[type]?.(content, { id: key, duration }),
        success: (content: string, options: MessageOptions = {}) => toast.success(content, options),
        warning: (content: string, options: MessageOptions = {}) => toast.warning(content, options),
        info: (content: string, options: MessageOptions = {}) => toast.info(content, options),
        error: (content: string, options: MessageOptions = {}) => toast.error(content, options),
        loading: (content: string, duration = Infinity) => toast.loading(content, { duration }),
    }), [])

    const showDedupedMessage = useCallback((type: ToastType, content?: string, options: MessageOptions = {}) => {
        if (!content) return

        const now = Date.now()
        const dedupeKey = options.key || `${type}:${content}`
        const dedupeWindow = options.dedupeWindow ?? MESSAGE_DEDUPE_WINDOW_MS
        const lastShownAt = messageShownAt.get(dedupeKey) ?? 0

        if (now - lastShownAt < dedupeWindow) {
            return
        }

        messageShownAt.set(dedupeKey, now)

        message.open({
            type,
            content,
            key: dedupeKey,
            duration: options.duration,
        })
    }, [message])

    /**
     * Default error-handling logic.
     * @param standardError - Standardized error object.
     */
    const handleDefaultError = useCallback((standardError: StandardError) => {
        const errorKey = `error:${standardError.code}:${standardError.message}`

        switch (standardError.type) {
            case ERROR_TYPES.BUSINESS_ERROR:
                showDedupedMessage('error', standardError.message, { key: errorKey })
                break
            case ERROR_TYPES.NETWORK_ERROR:
                showDedupedMessage('error', standardError.message, { key: errorKey })
                break
            case ERROR_TYPES.AUTH_ERROR:
                showDedupedMessage('error', standardError.message, { key: errorKey })
                break
            case ERROR_TYPES.SYSTEM_ERROR:
                showDedupedMessage('error', standardError.message, { key: errorKey })
                break
            default:
                showDedupedMessage('error', standardError.message, { key: errorKey })
        }
    }, [showDedupedMessage])

    /**
     * Generic helper for API errors.
     * @param error - Original error object.
     * @param defaultMessage - Default error message.
     * @param customHandler - Custom error handler.
     * @returns Standardized error object.
     */
    const handleError = useCallback((error: unknown, defaultMessage = '操作失败，请重试', customHandler: CustomErrorHandler | null = null): StandardError => {
        // Parse the error object.
        const standardError = parseError(error, defaultMessage)

        // Use the custom handler when one is provided.
        if (customHandler && typeof customHandler === 'function') {
            return customHandler(standardError) as StandardError
        }

        // Use the global error handler.
        const result = globalErrorHandler.handle(standardError)

        // Fall back to the default handler when the global handler does not consume the error.
        if (result === standardError) {
            handleDefaultError(standardError)
        }

        return standardError
    }, [handleDefaultError])

    /**
     * Handle business errors and always show a message.
     * @param error - Error object.
     * @param defaultMessage - Default error message.
     * @param customHandler - Custom error handler.
     * @returns Standardized error object.
     */
    const handleBusinessError = useCallback((error: unknown, defaultMessage = '操作失败，请重试', customHandler: CustomErrorHandler | null = null): StandardError => {
        const standardError = parseError(error, defaultMessage)

        if (customHandler && typeof customHandler === 'function') {
            return customHandler(standardError) as StandardError
        }

        showDedupedMessage('error', standardError.message, {
            key: `error:${standardError.code}:${standardError.message}`,
        })
        return standardError
    }, [showDedupedMessage])

    /**
     * Handle errors silently without showing a message.
     * @param error - Error object.
     * @param defaultMessage - Default error message.
     * @returns Standardized error object.
     */
    const handleSilentError = useCallback((error: unknown, defaultMessage = '操作失败，请重试'): StandardError => {
        return parseError(error, defaultMessage)
    }, [])

    /**
     * Handle network errors.
     * @param error - Error object.
     * @param customHandler - Custom error handler.
     * @returns Standardized error object.
     */
    const handleNetworkError = useCallback((error: unknown, customHandler: CustomErrorHandler | null = null): StandardError => {
        const standardError = parseError(error, '网络连接失败，请检查网络设置')

        if (customHandler && typeof customHandler === 'function') {
            return customHandler(standardError) as StandardError
        }

        if (standardError.type === ERROR_TYPES.NETWORK_ERROR) {
            showDedupedMessage('error', standardError.message, {
                key: `error:${standardError.code}:${standardError.message}`,
            })
        }

        return standardError
    }, [showDedupedMessage])

    /**
     * Register a global error handler.
     * @param errorType - Error type.
     * @param handler - Handler function.
     */
    const registerGlobalHandler = useCallback((errorType: string, handler: CustomErrorHandler) => {
        globalErrorHandler.register(errorType, handler)
    }, [])

    /**
     * Set the default global error handler.
     * @param handler - Default handler.
     */
    const setDefaultGlobalHandler = useCallback((handler: CustomErrorHandler) => {
        globalErrorHandler.setDefault(handler)
    }, [])

    /**
     * Show a success message.
     * @param msg - Success message.
     */
    const showSuccess = useCallback((msg: string) => {
        message.success(msg)
    }, [message])

    /**
     * Show a warning message.
     * @param msg - Warning message.
     */
    const showWarning = useCallback((msg: string) => {
        message.warning(msg)
    }, [message])

    /**
     * Show an informational message.
     * @param msg - Informational message.
     */
    const showInfo = useCallback((msg: string) => {
        message.info(msg)
    }, [message])

    /**
     * Show a loading message.
     * @param msg - Loading message.
     * @param duration - Duration.
     */
    const showLoading = useCallback((msg = '加载中...', duration = 0) => {
        return message.loading(msg, duration)
    }, [message])

    return useMemo(() => ({
        // Error-handling methods.
        handleError,
        handleBusinessError,
        handleSilentError,
        handleNetworkError,

        // Global error-handler management.
        registerGlobalHandler,
        setDefaultGlobalHandler,

        // Message display helpers.
        showSuccess,
        showWarning,
        showInfo,
        showLoading,

        // Raw API access (fallback).
        message,
    }), [
        handleBusinessError,
        handleError,
        handleNetworkError,
        handleSilentError,
        message,
        registerGlobalHandler,
        setDefaultGlobalHandler,
        showInfo,
        showLoading,
        showSuccess,
        showWarning,
    ])
}
