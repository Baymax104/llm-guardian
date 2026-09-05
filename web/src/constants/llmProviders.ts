import deepseekIcon from '@/assets/providers/deepseek.ico'
import kimiDarkIcon from '@/assets/providers/kimi-k-dark.svg'
import kimiLightIcon from '@/assets/providers/kimi-k-light.svg'
import openaiDarkIcon from '@/assets/providers/openai-white-monoblossom.svg'
import openaiLightIcon from '@/assets/providers/openai-black-monoblossom.svg'
import zhipuIcon from '@/assets/providers/zhipu.png'

export type ProviderIconDefinition =
  | {
      kind: 'asset'
      lightSrc: string
      darkSrc?: string
      className: string
    }
  | {
      kind: 'lucide'
      name: 'blocks'
      className: string
    }

/**
 * OpenAI 兼容模型提供商目录（前端常量）。
 *
 * 后端仅存 `provider` key 与 `base_url` 实际值；选择内置提供商时 base_url
 * 由本目录自动填充（表单内只读展示），选择 `custom` 时由用户输入。
 */
export interface LlmProvider {
  /** 存储与提交用的 key */
  key: string
  /** 显示名 */
  label: string
  /** 供应商图标描述 */
  icon: ProviderIconDefinition
  /** 默认 base_url；custom 无 */
  baseUrl?: string
}

export const CUSTOM_PROVIDER_KEY = 'custom'

export const llmProviders: LlmProvider[] = [
  {
    key: 'openai',
    label: 'OpenAI',
    icon: {
      kind: 'asset',
      lightSrc: openaiLightIcon,
      darkSrc: openaiDarkIcon,
      className: 'size-5',
    },
    baseUrl: 'https://api.openai.com/v1',
  },
  {
    key: 'deepseek',
    label: 'DeepSeek',
    icon: {
      kind: 'asset',
      lightSrc: deepseekIcon,
      className: 'size-[21px]',
    },
    baseUrl: 'https://api.deepseek.com/v1',
  },
  {
    key: 'moonshot',
    label: 'Moonshot Kimi',
    icon: {
      kind: 'asset',
      lightSrc: kimiLightIcon,
      darkSrc: kimiDarkIcon,
      className: 'h-[21px] w-5',
    },
    baseUrl: 'https://api.moonshot.cn/v1',
  },
  {
    key: 'zhipu',
    label: '智谱 GLM',
    icon: {
      kind: 'asset',
      lightSrc: zhipuIcon,
      className: 'size-5',
    },
    baseUrl: 'https://open.bigmodel.cn/api/paas/v4',
  },
  {
    key: CUSTOM_PROVIDER_KEY,
    label: '自定义',
    icon: {
      kind: 'lucide',
      name: 'blocks',
      className: 'size-[19px]',
    },
  },
]

export const getProvider = (key: string): LlmProvider | undefined => llmProviders.find((item) => item.key === key)

export const getProviderLabel = (key: string): string => getProvider(key)?.label ?? key
