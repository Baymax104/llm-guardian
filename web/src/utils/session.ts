import type { MenuItem, UserInfo } from '@/types/api'

const ACCESS_TOKEN_KEY = 'accessToken'
const REFRESH_SESSION_KEY = 'refreshSession'
const USER_INFO_KEY = 'userInfo'
const USER_MENUS_KEY = 'userMenus'
const USER_API_PERMISSIONS_KEY = 'userApiPermissions'
const SESSION_UPDATED_EVENT = 'app:session-updated'
const storage = window.sessionStorage

type SessionListener = () => void

const emitSessionUpdated = (): void => {
  window.dispatchEvent(new Event(SESSION_UPDATED_EVENT))
}

export const getAccessToken = (): string | null => storage.getItem(ACCESS_TOKEN_KEY)

export const setAccessToken = (token: string | null | undefined): void => {
  if (token) {
    storage.setItem(ACCESS_TOKEN_KEY, token)
  } else {
    storage.removeItem(ACCESS_TOKEN_KEY)
  }
  emitSessionUpdated()
}

export const hasRefreshSession = (): boolean => storage.getItem(REFRESH_SESSION_KEY) === '1'

export const markRefreshSession = (enabled: boolean): void => {
  if (enabled) {
    storage.setItem(REFRESH_SESSION_KEY, '1')
  } else {
    storage.removeItem(REFRESH_SESSION_KEY)
  }
  emitSessionUpdated()
}

export const getStoredUserInfo = (): UserInfo | null => {
  const raw = storage.getItem(USER_INFO_KEY)
  if (!raw) {
    return null
  }

  try {
    return JSON.parse(raw) as UserInfo
  } catch {
    storage.removeItem(USER_INFO_KEY)
    return null
  }
}

export const setStoredUserInfo = (userInfo: UserInfo | null | undefined): void => {
  if (userInfo) {
    storage.setItem(USER_INFO_KEY, JSON.stringify(userInfo))
  } else {
    storage.removeItem(USER_INFO_KEY)
  }
  emitSessionUpdated()
}

export const getStoredMenus = (): MenuItem[] => {
  const raw = storage.getItem(USER_MENUS_KEY)
  if (!raw) {
    return []
  }

  try {
    return JSON.parse(raw) as MenuItem[]
  } catch {
    storage.removeItem(USER_MENUS_KEY)
    return []
  }
}

export const setStoredMenus = (menus: MenuItem[]): void => {
  if (Array.isArray(menus) && menus.length > 0) {
    storage.setItem(USER_MENUS_KEY, JSON.stringify(menus))
  } else {
    storage.removeItem(USER_MENUS_KEY)
  }
  emitSessionUpdated()
}

export const getStoredApiPermissions = (): string[] => {
  const raw = storage.getItem(USER_API_PERMISSIONS_KEY)
  if (!raw) {
    return []
  }

  try {
    return JSON.parse(raw) as string[]
  } catch {
    storage.removeItem(USER_API_PERMISSIONS_KEY)
    return []
  }
}

export const setStoredApiPermissions = (permissions: string[]): void => {
  if (Array.isArray(permissions) && permissions.length > 0) {
    storage.setItem(USER_API_PERMISSIONS_KEY, JSON.stringify(permissions))
  } else {
    storage.removeItem(USER_API_PERMISSIONS_KEY)
  }
  emitSessionUpdated()
}

export const hasSession = (): boolean => Boolean(getAccessToken() || hasRefreshSession())

export const clearSession = (): void => {
  storage.removeItem(ACCESS_TOKEN_KEY)
  storage.removeItem(REFRESH_SESSION_KEY)
  storage.removeItem(USER_INFO_KEY)
  storage.removeItem(USER_MENUS_KEY)
  storage.removeItem(USER_API_PERMISSIONS_KEY)
  emitSessionUpdated()
}

export const subscribeSessionChange = (listener: SessionListener): SessionListener => {
  window.addEventListener(SESSION_UPDATED_EVENT, listener)
  window.addEventListener('storage', listener)

  return () => {
    window.removeEventListener(SESSION_UPDATED_EVENT, listener)
    window.removeEventListener('storage', listener)
  }
}
