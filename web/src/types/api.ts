/**
 * API DTO types aligned with backend Pydantic schemas (`app/schemas/`)
 * and the unified response envelope (`app/schemas/base.py`).
 *
 * Field names intentionally keep the backend snake_case — the API layer
 * does not apply camelCase aliasing.
 */

/* ------------------------------------------------------------------------- *
 * Response envelope
 * ------------------------------------------------------------------------- */

/** Unified business envelope: `{ code, msg, data }`. Success when code is 200 or 0. */
export interface ApiEnvelope<T = unknown> {
  code: number
  msg: string
  data: T
}

/** Paginated envelope (`SuccessExtra`): list payload plus pagination metadata. */
export interface PaginatedEnvelope<T> extends ApiEnvelope<T[]> {
  total: number
  page: number
  page_size: number
  /** Cursor pagination extras (only present on cursor-paginated endpoints). */
  has_more?: boolean
  next_cursor?: string | null
}

/* ------------------------------------------------------------------------- *
 * Auth
 * ------------------------------------------------------------------------- */

/** `CredentialsSchema` */
export interface LoginPayload {
  username: string
  password: string
}

/** Login/refresh token payload. `refresh_token` is omitted on public responses (cookie-scoped). */
export interface TokenPayload {
  access_token: string
  refresh_token?: string
  username?: string
  token_type?: string
}

/** `UpdatePassword` */
export interface UpdatePasswordPayload {
  old_password: string
  new_password: string
}

/** Runtime password policy (`password_service.get_policy`). */
export interface PasswordPolicy {
  password_min_length: number
  password_require_uppercase: boolean
  password_require_lowercase: boolean
  password_require_digits: boolean
  password_require_special: boolean
}

/* ------------------------------------------------------------------------- *
 * Users & session
 * ------------------------------------------------------------------------- */

/** Role summary embedded in user payloads. */
export interface UserRoleRef {
  id: number
  name: string
  desc?: string | null
}

/** `BaseUser` / `User.to_dict()` (userinfo endpoint). */
export interface UserInfo {
  id: number
  username: string
  nickname?: string | null
  avatar?: string | null
  email?: string | null
  phone?: string | null
  is_active?: boolean
  is_superuser?: boolean
  created_at?: string | null
  updated_at?: string | null
  last_login?: string | null
  roles?: UserRoleRef[]
}

/** `UserCreate` */
export interface UserCreatePayload {
  email: string
  username: string
  password: string
  nickname?: string | null
  phone?: string | null
  is_active?: boolean
  is_superuser?: boolean
  role_ids?: number[]
}

/** `UserUpdate` (partial) */
export interface UserUpdatePayload {
  id: number
  username?: string
  email?: string
  nickname?: string | null
  phone?: string | null
  password?: string
  is_active?: boolean
  is_superuser?: boolean
  role_ids?: number[]
}

/** Profile update (`update_profile`, JSON or multipart form). */
export interface ProfileUpdatePayload {
  nickname?: string | null
  phone?: string | null
  email?: string
  avatar?: string | null
}

/* ------------------------------------------------------------------------- *
 * Navigation menus
 * ------------------------------------------------------------------------- */

/** Menu tree node (`app/services/navigation.py`). */
export interface MenuItem {
  path: string
  title: string
  icon: string
  children: MenuItem[]
}

/* ------------------------------------------------------------------------- *
 * Roles
 * ------------------------------------------------------------------------- */

/** `BaseRole` */
export interface RoleItem {
  id: number
  name: string
  desc: string
  menu_paths: string[]
  api_ids: number[]
  users?: unknown[]
  created_at?: string | null
  updated_at?: string | null
}

/** `RoleCreate` */
export interface RoleCreatePayload {
  name: string
  desc?: string
  menu_paths?: string[]
  api_ids?: number[]
}

/** `RoleUpdate` (partial) */
export interface RoleUpdatePayload {
  id: number
  name?: string
  desc?: string
  menu_paths?: string[]
  api_ids?: number[]
}

/** Row of `/role/list`（role dict + 聚合计数）. */
export interface RoleListItem extends RoleItem {
  menu_count?: number
  api_count?: number
  user_count?: number
}

/** Assignable menu tree node（`/role/permission_options`）. */
export interface RoleMenuNode {
  name: string
  path: string
  icon?: string
  redirect?: string
  is_hidden?: boolean
  order?: number
  children?: RoleMenuNode[]
}

/** API permission group（`/role/permission_options`）. */
export interface RoleApiGroup {
  tag: string
  items: ApiItem[]
}

/** `/role/permission_options` payload. */
export interface RolePermissionOptions {
  menu_tree: RoleMenuNode[]
  api_groups: RoleApiGroup[]
}

/* ------------------------------------------------------------------------- *
 * API metadata management
 * ------------------------------------------------------------------------- */

export type ApiMethod = 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH' | 'HEAD' | 'OPTIONS'

/** `BaseApi` */
export interface ApiItem {
  id: number
  path: string
  summary: string
  method: ApiMethod | string
  tags: string
  created_at?: string | null
  updated_at?: string | null
}

/** `/api/tags` 标签选项 */
export interface ApiTagOption {
  label: string
  value: string
  count: number
}

/** `ApiCreate` */
export interface ApiCreatePayload {
  path: string
  summary?: string
  method: ApiMethod | string
  tags: string
}

/** `ApiUpdate` */
export interface ApiUpdatePayload extends ApiCreatePayload {
  id: number
}

/* ------------------------------------------------------------------------- *
 * Audit logs
 * ------------------------------------------------------------------------- */

/** `app/models/audit_log.py` */
export interface AuditLogItem {
  id: number
  user_id: number
  username: string
  module: string
  summary: string
  method: string
  path: string
  status: number
  response_time: number
  request_args?: Record<string, unknown> | null
  response_body?: unknown
  ip_address: string
  user_agent: string
  operation_type: string
  log_level: string
  created_at?: string | null
  updated_at?: string | null
}

/** Audit log statistics payload (charts). */
export interface AuditLogStatistics {
  [key: string]: unknown
}

/* ------------------------------------------------------------------------- *
 * System settings (runtime config)
 * ------------------------------------------------------------------------- */

export type StorageProvider = 'local' | 'oss'
export type NotificationPosition =
  | 'top-left'
  | 'top-center'
  | 'top-right'
  | 'bottom-left'
  | 'bottom-center'
  | 'bottom-right'
export type LoginPageImageMode = 'contain' | 'cover' | 'fill' | 'none'

/** `ApplicationRuntimeSettings` */
export interface ApplicationSettings {
  app_title: string
  project_name: string
  app_description: string
  login_page_image_url: string
  login_page_image_mode: LoginPageImageMode | string
  login_page_image_zoom: number
  login_page_image_position_x: number
  login_page_image_position_y: number
  notification_position: NotificationPosition | string
  notification_duration: number
  notification_visible_toasts: number
  /** 代理调用对外 Base URL；空串表示回退前端页面 origin */
  proxy_base_url: string
  /** 系统时区（IANA 名称），用于前端时间展示 */
  timezone: string
}

/** `LoggingRuntimeSettings` */
export interface LoggingSettings {
  log_retention_days: number
  log_rotation: string
  log_max_file_size: string
}

/** `SecurityRuntimeSettings` */
export interface SecuritySettings {
  password_min_length: number
  password_require_uppercase: boolean
  password_require_lowercase: boolean
  password_require_digits: boolean
  password_require_special: boolean
  rate_limit_enabled: boolean
  rate_limit_max_requests: number
  rate_limit_window_seconds: number
  ip_whitelist: string
}

/** `StorageRuntimeSettings` */
export interface StorageSettings {
  provider: StorageProvider | string
  local_full_url: string
  oss_access_key_id: string
  oss_access_key_secret: string
  oss_bucket_name: string
  oss_endpoint: string
  oss_bucket_domain: string
}

/** Settings update payloads are partial versions of the detail shapes. */
export type ApplicationSettingsUpdate = Partial<ApplicationSettings>
export type LoggingSettingsUpdate = Partial<LoggingSettings>
export type SecuritySettingsUpdate = Partial<SecuritySettings>
export type StorageSettingsUpdate = Partial<StorageSettings>

/* ------------------------------------------------------------------------- *
 * Uploads
 * ------------------------------------------------------------------------- */

/** `FileInfo` */
export interface UploadedFile {
  url: string
  name: string
  size: number
}

/** `OSSFileInfo` */
export interface OssFile {
  url: string
  name: string
  key: string
  size: number
  last_modified: string
}

/* ------------------------------------------------------------------------- *
 * Platform overview (`/base/overview`, consumed by Dashboard)
 * ------------------------------------------------------------------------- */

export interface OverviewSummary {
  [key: string]: number
}

export interface OverviewSystemMeta {
  app_title?: string
  version?: string
  database?: string
  [key: string]: unknown
}

/** 近 7 天审计趋势项 */
export interface OverviewTrendItem {
  date: string
  count: number
}

/** 模块活跃 / 状态码分布项 */
export interface OverviewChartItem {
  key: string
  label: string
  count: number
  share: number
}

/** 最近操作记录项 */
export interface OverviewActivity {
  id: number
  username: string
  module: string
  action: string
  status: number | null
  response_time: number | null
  created_at: string | null
  [key: string]: unknown
}

export interface OverviewData {
  summary: OverviewSummary
  system: OverviewSystemMeta
  audit_trend: OverviewTrendItem[]
  charts: {
    module_activity?: OverviewChartItem[]
    status_distribution?: OverviewChartItem[]
    [key: string]: unknown
  }
  recent_activities: OverviewActivity[]
}

/* ==================== 安全模块（LLM Guardian 1.0） ==================== */

/** 模型代理配置 */
export interface ProxyConfig {
  id: number
  name: string
  /** 调用标识：调用方请求体 model 参数取值，用户内唯一 */
  slug: string
  /** 模型提供商 key（llmProviders 目录 key，自定义为 'custom'） */
  provider: string
  base_url: string
  /** 上游模型标识（转发时替换 model 参数） */
  upstream_model: string
  enabled: boolean
  rule_count?: number
  created_at: string
  updated_at: string
}

export type ProxyCreatePayload = Omit<ProxyConfig, 'id' | 'rule_count' | 'created_at' | 'updated_at'> & {
  /** 上游 API Key：新建必填；编辑留空表示保持不变（列表永不回显） */
  upstream_api_key?: string
}
export type ProxyUpdatePayload = ProxyCreatePayload & { id: number }

/** API Key（列表项，仅掩码） */
export interface ApiKeyItem {
  id: number
  name: string
  masked_key: string
  created_at: string
}

/** API Key 创建响应：一次性携带明文 */
export type ApiKeyCreated = ApiKeyItem & { key: string }

export type SafetyRuleType = 'word_list' | 'pattern' | 'length' | 'json' | 'ai'
export type RuleTarget = 'input' | 'output'
export type ViolateOn = 'hit' | 'miss'
export type PatternPreset = 'email' | 'url' | 'ip'
export type AiIntensity = 'loose' | 'standard' | 'strict'

export interface WordListConfig {
  words: string[]
  match_mode: 'any' | 'all'
  violate_on: ViolateOn
}

export type PatternConfig =
  | { source: 'predefined'; preset: PatternPreset; violate_on: ViolateOn }
  | { source: 'custom'; regex: string; violate_on: ViolateOn }

export interface LengthConfig {
  max_length: number
  violate_on: ViolateOn
}

export interface JsonConfig {
  violate_on: ViolateOn
  /** 可选 JSON Schema：存在时启用结构校验（后端按 $schema 分派，缺省 Draft 2020-12） */
  schema?: Record<string, unknown> | null
}

export interface AiConfig {
  model_id: number
  intensity: AiIntensity
  prompt: string
}

export type SafetyRuleConfig = WordListConfig | PatternConfig | LengthConfig | JsonConfig | AiConfig

export type SafetyRuleCreatePayload = {
  name: string
  rule_type: SafetyRuleType
  target: RuleTarget
  enabled: boolean
  config: SafetyRuleConfig
}
export type SafetyRuleUpdatePayload = SafetyRuleCreatePayload & { id: number }

/** 安全规则 */
export interface SafetyRule {
  id: number
  name: string
  rule_type: SafetyRuleType
  target: RuleTarget
  enabled: boolean
  config: SafetyRuleConfig
  usage_count?: number
  created_at: string
  updated_at: string
}

/** 安全模型（OpenAI 兼容审核模型配置） */
export interface SafetyModel {
  id: number
  name: string
  provider: string
  base_url: string
  model: string
  usage_count?: number
  created_at: string
  updated_at: string
}

export type SafetyModelCreatePayload = Omit<SafetyModel, 'id' | 'usage_count' | 'created_at' | 'updated_at'> & {
  /** API Key：新建必填；编辑留空表示保持不变（列表永不回显） */
  api_key?: string
}
export type SafetyModelUpdatePayload = SafetyModelCreatePayload & { id: number }

/** 代理-规则绑定 */
export interface ProxyRuleBinding {
  rule_ids: number[]
}

/** 仪表盘时间范围 */
export type DashboardRange = '24h' | '7d' | '30d'

/** 仪表盘 KPI 指标 */
export interface DashboardKpi {
  total: number
  blocked: number
  avg_duration_ms: number
  blocked_rate: number
}

/** 趋势分桶（时间正序） */
export interface TrendBucket {
  label: string
  total: number
  blocked: number
}

/** 按代理聚合 Top N */
export interface ProxyTopItem {
  proxy_id: number
  proxy_name: string
  total: number
  blocked: number
}

/** 按规则聚合 Top N（拦截归因） */
export interface RuleTopItem {
  rule_id: number
  rule_name: string
  count: number
}

/** 仪表盘统计聚合数据 */
export interface DashboardStats {
  range: DashboardRange
  kpi: DashboardKpi
  trend: TrendBucket[]
  proxy_top: ProxyTopItem[]
  rule_top: RuleTopItem[]
}

/** 调用结果（call_log.outcome） */
export type CallOutcome = 'success' | 'blocked' | 'upstream_error'

/** 调用明细行 */
export interface CallLogItem {
  id: number
  proxy_id: number
  proxy_name: string
  api_key_id: number | null
  stream: boolean
  outcome: CallOutcome
  blocked_rule_id: number | null
  blocked_rule_name: string | null
  duration_ms: number
  error_message: string | null
  created_at: string
}

/** 调用明细分页响应 */
export interface CallLogPage {
  data: CallLogItem[]
  total: number
  page_size: number
  has_more: boolean
  next_cursor: string | null
}
