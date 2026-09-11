import type { AxiosResponse } from 'axios'
import request, { http } from '@/utils/request'
import { MOCK_SAFETY_ENABLED } from '@/mocks'
import {
  injectSafetyMenu,
  mockApiKeysApi,
  mockProxiesApi,
  mockSafetyModelsApi,
  mockSafetyRulesApi,
} from '@/mocks'
import type {
  ApiCreatePayload,
  ApiEnvelope,
  ApiItem,
  ApiKeyCreated,
  ApiKeyItem,
  ApiTagOption,
  ApiUpdatePayload,
  ApplicationSettings,
  ApplicationSettingsUpdate,
  AuditLogItem,
  AuditLogStatistics,
  CallLogPage,
  DashboardRange,
  DashboardStats,
  LoggingSettings,
  LoggingSettingsUpdate,
  LoginPayload,
  MenuItem,
  OssFile,
  OverviewData,
  PaginatedEnvelope,
  PasswordPolicy,
  ProfileUpdatePayload,
  ProxyConfig,
  ProxyCreatePayload,
  ProxyRuleBinding,
  ProxyUpdatePayload,
  RoleCreatePayload,
  RoleItem,
  RoleListItem,
  RolePermissionOptions,
  RoleUpdatePayload,
  SafetyModel,
  SafetyModelCreatePayload,
  SafetyModelUpdatePayload,
  SafetyRule,
  SafetyRuleCreatePayload,
  SafetyRuleUpdatePayload,
  SecuritySettings,
  SecuritySettingsUpdate,
  StorageSettings,
  StorageSettingsUpdate,
  TokenPayload,
  UpdatePasswordPayload,
  UploadedFile,
  UserInfo,
  UserCreatePayload,
  UserUpdatePayload,
} from '@/types/api'

const multipartConfig = (data: unknown) =>
  data instanceof FormData
    ? {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    : undefined

export default {
    // Authentication APIs.
    auth: {
        login: (data: LoginPayload): Promise<ApiEnvelope<TokenPayload>> =>
            http.post('/base/access_token', data, { noNeedToken: true, noAuthRefresh: true }),
        refreshToken: (): Promise<ApiEnvelope<TokenPayload>> =>
            http.post('/base/refresh_token', undefined, { noNeedToken: true, noAuthRefresh: true }),
        getAppMeta: (): Promise<ApiEnvelope<ApplicationSettings>> =>
            http.get('/base/app_meta', { noNeedToken: true, noAuthRefresh: true }),
        getOverview: (): Promise<ApiEnvelope<OverviewData>> => http.get('/base/overview'),
        getUserInfo: (): Promise<ApiEnvelope<UserInfo>> => http.get('/base/userinfo'),
        getUserMenu: (): Promise<ApiEnvelope<MenuItem[]>> =>
            http.get<ApiEnvelope<MenuItem[]>>('/base/usermenu').then((response) => (MOCK_SAFETY_ENABLED ? injectSafetyMenu(response) : response)),
        getUserApi: (): Promise<ApiEnvelope<string[]>> => http.get('/base/userapi'),
        getPasswordPolicy: (): Promise<ApiEnvelope<PasswordPolicy>> => http.get('/base/password_policy'),
        updatePassword: (data: UpdatePasswordPayload): Promise<ApiEnvelope<unknown>> =>
            http.post('/base/update_password', data),
        updateProfile: (data: ProfileUpdatePayload | FormData = {}): Promise<ApiEnvelope<unknown>> =>
            http.post('/base/update_profile', data, multipartConfig(data)),
        uploadAvatar: (file: File): Promise<ApiEnvelope<UploadedFile>> => {
            const formData = new FormData()
            formData.append('file', file)
            return http.post('/base/upload_avatar', formData, {
                headers: {
                    'Content-Type': 'multipart/form-data'
                }
            })
        },
        logout: (): Promise<ApiEnvelope<unknown>> => http.post('/base/logout'),
    },

    // System settings APIs.
    systemSettings: {
        getApplicationSettings: (): Promise<ApiEnvelope<ApplicationSettings>> =>
            http.get('/system_settings/application'),
        updateApplicationSettings: (data: ApplicationSettingsUpdate | FormData = {}): Promise<ApiEnvelope<unknown>> =>
            http.post('/system_settings/application', data, multipartConfig(data)),
        getLoggingSettings: (): Promise<ApiEnvelope<LoggingSettings>> => http.get('/system_settings/logging'),
        updateLoggingSettings: (data: LoggingSettingsUpdate = {}): Promise<ApiEnvelope<unknown>> =>
            http.post('/system_settings/logging', data),
        getSecuritySettings: (): Promise<ApiEnvelope<SecuritySettings>> => http.get('/system_settings/security'),
        updateSecuritySettings: (data: SecuritySettingsUpdate = {}): Promise<ApiEnvelope<unknown>> =>
            http.post('/system_settings/security', data),
        getStorageSettings: (): Promise<ApiEnvelope<StorageSettings>> => http.get('/system_settings/storage'),
        updateStorageSettings: (data: StorageSettingsUpdate = {}): Promise<ApiEnvelope<unknown>> =>
            http.post('/system_settings/storage', data),
    },

    // User management APIs.
    users: {
        getList: (params: Record<string, unknown> = {}): Promise<PaginatedEnvelope<UserInfo>> =>
            http.get('/user/list', { params }),
        getById: (id: number): Promise<ApiEnvelope<UserInfo>> => http.get(`/user/get`, { params: { id } }),
        create: (data: UserCreatePayload): Promise<ApiEnvelope<unknown>> => http.post('/user/create', data),
        update: (data: UserUpdatePayload): Promise<ApiEnvelope<unknown>> => http.post('/user/update', data),
        delete: (data: { user_id: number }): Promise<ApiEnvelope<unknown>> =>
            http.delete(`/user/delete`, { params: data }),
        resetPassword: (data: { user_id: number; new_password: string }): Promise<ApiEnvelope<unknown>> =>
            http.post(`/user/reset_password`, data),
    },

    // Role management APIs.
    roles: {
        getList: (params: Record<string, unknown> = {}): Promise<PaginatedEnvelope<RoleListItem>> =>
            http.get('/role/list', { params }),
        getById: (roleId: number): Promise<ApiEnvelope<RoleItem>> =>
            http.get('/role/get', { params: { role_id: roleId } }),
        getPermissionOptions: (): Promise<ApiEnvelope<RolePermissionOptions>> => http.get('/role/permission_options'),
        create: (data: RoleCreatePayload): Promise<ApiEnvelope<unknown>> => http.post('/role/create', data),
        update: (data: RoleUpdatePayload): Promise<ApiEnvelope<unknown>> => http.post('/role/update', data),
        delete: (data: { role_id: number }): Promise<ApiEnvelope<unknown>> =>
            http.delete('/role/delete', { params: data }),
    },

    // API management APIs.
    apis: {
        getList: (params: Record<string, unknown> = {}): Promise<PaginatedEnvelope<ApiItem>> =>
            http.get('/api/list', { params }),
        create: (data: ApiCreatePayload): Promise<ApiEnvelope<unknown>> => http.post('/api/create', data),
        update: (data: ApiUpdatePayload): Promise<ApiEnvelope<unknown>> => http.post('/api/update', data),
        delete: (data: Record<string, unknown>): Promise<ApiEnvelope<unknown>> =>
            http.delete('/api/delete', { params: data }),
        refresh: (): Promise<ApiEnvelope<unknown>> => http.post('/api/refresh'),
        getTags: (): Promise<ApiEnvelope<ApiTagOption[]>> => http.get('/api/tags'),
    },
    // Audit log APIs.
    auditLogs: {
        getList: (params: Record<string, unknown> = {}): Promise<PaginatedEnvelope<AuditLogItem>> =>
            http.get('/auditlog/list', { params }),
        getDetail: (id: number | string): Promise<ApiEnvelope<AuditLogItem>> =>
            http.get(`/auditlog/detail/${id}`),
        delete: (id: number | string): Promise<ApiEnvelope<unknown>> => http.delete(`/auditlog/delete/${id}`),
        batchDelete: (data: { ids: Array<number | string> }): Promise<ApiEnvelope<unknown>> =>
            http.delete('/auditlog/batch_delete', { data }),
        clear: (params: Record<string, unknown> = {}): Promise<ApiEnvelope<unknown>> =>
            http.delete('/auditlog/clear', { params }),
        export: (data: Record<string, unknown> = {}): Promise<ApiEnvelope<unknown>> =>
            http.post('/auditlog/export', data),
        download: (filename: string): Promise<AxiosResponse<Blob>> =>
            request.get(`/auditlog/download/${filename}`, { responseType: 'blob' }),
        getStatistics: (params: Record<string, unknown> = {}): Promise<ApiEnvelope<AuditLogStatistics>> =>
            http.get('/auditlog/statistics', { params }),
    },

    // File upload APIs.
    upload: {
        // Upload a single image.
        uploadImage: (file: File): Promise<ApiEnvelope<UploadedFile>> => {
            const formData = new FormData()
            formData.append('file', file)
            return http.post('/upload/image', formData, {
                headers: {
                    'Content-Type': 'multipart/form-data'
                }
            })
        },
        // Upload multiple files.
        uploadFiles: (files: File[]): Promise<ApiEnvelope<UploadedFile[]>> => {
            const formData = new FormData()
            files.forEach(file => {
                formData.append('files', file)
            })
            return http.post('/upload/files', formData, {
                headers: {
                    'Content-Type': 'multipart/form-data'
                }
            })
        },
        // Get the file list.
        getFiles: (params: Record<string, unknown> = {}): Promise<PaginatedEnvelope<OssFile>> =>
            http.get('/upload/list', { params }),
        // Delete a file.
        deleteFile: (fileKey: string): Promise<ApiEnvelope<boolean>> =>
            http.delete('/upload/delete', { params: { file_key: fileKey } })
    },

    // Model proxy APIs（mock 阶段走本地模拟层）.
    proxies: {
        getList: (): Promise<ApiEnvelope<ProxyConfig[]>> =>
            MOCK_SAFETY_ENABLED ? mockProxiesApi.getList() : http.get('/proxies/list'),
        create: (data: ProxyCreatePayload): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockProxiesApi.create(data) : http.post('/proxies/create', data),
        update: (data: ProxyUpdatePayload): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockProxiesApi.update(data) : http.post('/proxies/update', data),
        updateStatus: (data: { proxy_id: number; enabled: boolean }): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockProxiesApi.updateStatus(data) : http.post('/proxies/status', data),
        delete: (data: { proxy_id: number }): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockProxiesApi.delete(data) : http.delete('/proxies/delete', { params: data }),
        getBindings: (proxyId: number): Promise<ApiEnvelope<ProxyRuleBinding>> =>
            MOCK_SAFETY_ENABLED ? mockProxiesApi.getBindings(proxyId) : http.get('/proxies/bindings', { params: { proxy_id: proxyId } }),
        updateBindings: (data: { proxy_id: number; rule_ids: number[] }): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockProxiesApi.updateBindings(data) : http.post('/proxies/bindings', data),
    },

    // API Key APIs（mock 阶段走本地模拟层）.
    apiKeys: {
        getList: (): Promise<ApiEnvelope<ApiKeyItem[]>> =>
            MOCK_SAFETY_ENABLED ? mockApiKeysApi.getList() : http.get('/api_keys/list'),
        create: (data: { name: string }): Promise<ApiEnvelope<ApiKeyCreated>> =>
            MOCK_SAFETY_ENABLED ? mockApiKeysApi.create(data) : http.post('/api_keys/create', data),
        delete: (data: { key_id: number }): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockApiKeysApi.delete(data) : http.delete('/api_keys/delete', { params: data }),
    },

    // Safety rule APIs（mock 阶段走本地模拟层）.
    safetyRules: {
        getList: (): Promise<ApiEnvelope<SafetyRule[]>> =>
            MOCK_SAFETY_ENABLED ? mockSafetyRulesApi.getList() : http.get('/safety_rules/list'),
        create: (data: SafetyRuleCreatePayload): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockSafetyRulesApi.create(data) : http.post('/safety_rules/create', data),
        update: (data: SafetyRuleUpdatePayload): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockSafetyRulesApi.update(data) : http.post('/safety_rules/update', data),
        updateStatus: (data: { rule_id: number; enabled: boolean }): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockSafetyRulesApi.updateStatus(data) : http.post('/safety_rules/status', data),
        delete: (data: { rule_id: number }): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockSafetyRulesApi.delete(data) : http.delete('/safety_rules/delete', { params: data }),
    },

    // Safety model APIs（mock 阶段走本地模拟层）.
    safetyModels: {
        getList: (): Promise<ApiEnvelope<SafetyModel[]>> =>
            MOCK_SAFETY_ENABLED ? mockSafetyModelsApi.getList() : http.get('/safety_models/list'),
        create: (data: SafetyModelCreatePayload): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockSafetyModelsApi.create(data) : http.post('/safety_models/create', data),
        update: (data: SafetyModelUpdatePayload): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockSafetyModelsApi.update(data) : http.post('/safety_models/update', data),
        delete: (data: { model_id: number }): Promise<ApiEnvelope<unknown>> =>
            MOCK_SAFETY_ENABLED ? mockSafetyModelsApi.delete(data) : http.delete('/safety_models/delete', { params: data }),
    },

    // Business dashboard APIs（LLM Guardian 1.2，仅真实后端）.
    dashboards: {
        getStats: (range: DashboardRange = '7d'): Promise<ApiEnvelope<DashboardStats>> =>
            http.get('/dashboard/stats', { params: { range } }),
        getLogs: (page_size = 10, cursor?: string | null): Promise<ApiEnvelope<CallLogPage>> =>
            http.get('/dashboard/logs', { params: { page_size, ...(cursor ? { cursor } : {}) } }),
    },
}
