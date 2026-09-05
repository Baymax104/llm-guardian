/**
 * OpenAI 兼容模型提供商目录（前端常量）。
 *
 * 后端仅存 `provider` key 与 `base_url` 实际值；选择内置提供商时 base_url
 * 由本目录自动填充（表单内只读展示），选择 `custom` 时由用户输入。
 * 1.0 品牌图标使用缩写圆形徽标，后续版本可替换为品牌 SVG。
 */
export interface LlmProvider {
  /** 存储与提交用的 key */
  key: string
  /** 显示名 */
  label: string
  /** 徽标缩写（1-2 字符） */
  short: string
  /** 徽标底色（tailwind class） */
  badgeClass: string
  /** 默认 base_url；custom 无 */
  baseUrl?: string
}

export const CUSTOM_PROVIDER_KEY = 'custom'

export const llmProviders: LlmProvider[] = [
  {
    key: 'openai',
    label: 'OpenAI',
    short: 'OA',
    badgeClass: 'bg-foreground text-background',
    baseUrl: 'https://api.openai.com/v1',
  },
  {
    key: 'deepseek',
    label: 'DeepSeek',
    short: 'DS',
    badgeClass: 'bg-blue-600 text-white',
    baseUrl: 'https://api.deepseek.com/v1',
  },
  {
    key: 'moonshot',
    label: 'Moonshot Kimi',
    short: 'MS',
    badgeClass: 'bg-slate-800 text-white dark:bg-slate-700',
    baseUrl: 'https://api.moonshot.cn/v1',
  },
  {
    key: 'zhipu',
    label: '智谱 GLM',
    short: 'GLM',
    badgeClass: 'bg-indigo-500 text-white',
    baseUrl: 'https://open.bigmodel.cn/api/paas/v4',
  },
  {
    key: CUSTOM_PROVIDER_KEY,
    label: '自定义',
    short: 'CU',
    badgeClass: 'bg-muted text-muted-foreground',
  },
]

export const getProvider = (key: string): LlmProvider | undefined => llmProviders.find((item) => item.key === key)

export const getProviderLabel = (key: string): string => getProvider(key)?.label ?? key
