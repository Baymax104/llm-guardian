import deepseekSvg from '@/assets/providers/deepseek.svg?raw'
import kimiSvg from '@/assets/providers/kimi.svg?raw'
import openaiSvg from '@/assets/providers/openai.svg?raw'
import zaiSvg from '@/assets/providers/zai.svg?raw'

export type ProviderIconDefinition =
  | {
      /** 内联官方 SVG；彩色变体为固定品牌色，单色变体 fill=currentColor 随主题变色 */
      kind: 'asset'
      src: string
    }
  | {
      kind: 'lucide'
      name: 'blocks'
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
    icon: { kind: 'asset', src: openaiSvg },
    baseUrl: 'https://api.openai.com/v1',
  },
  {
    key: 'deepseek',
    label: 'DeepSeek',
    icon: { kind: 'asset', src: deepseekSvg },
    baseUrl: 'https://api.deepseek.com/v1',
  },
  {
    key: 'moonshot',
    label: 'Moonshot Kimi',
    icon: { kind: 'asset', src: kimiSvg },
    baseUrl: 'https://api.moonshot.cn/v1',
  },
  {
    key: 'zhipu',
    label: '智谱 AI',
    icon: { kind: 'asset', src: zaiSvg },
    baseUrl: 'https://open.bigmodel.cn/api/paas/v4',
  },
  {
    key: 'zhipu-coding',
    label: '智谱 AI Coding Plan',
    icon: { kind: 'asset', src: zaiSvg },
    baseUrl: 'https://open.bigmodel.cn/api/coding/paas/v4',
  },
  {
    key: CUSTOM_PROVIDER_KEY,
    label: '自定义',
    icon: { kind: 'lucide', name: 'blocks' },
  },
]

export const getProvider = (key: string): LlmProvider | undefined => llmProviders.find((item) => item.key === key)

export const getProviderLabel = (key: string): string => getProvider(key)?.label ?? key
