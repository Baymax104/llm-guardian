import { getProvider } from '@/constants/llmProviders'
import { cn } from '@/lib/utils'

import ProviderIcon from './ProviderIcon'

interface ProviderBadgeProps {
  provider: string
  className?: string
}

/** 模型提供商图标 + 名称（代理管理与安全模型页共用） */
const ProviderBadge = ({ provider, className }: ProviderBadgeProps) => {
  const meta = getProvider(provider)

  return (
    <span className={cn('inline-flex items-center gap-2', className)}>
      <ProviderIcon provider={provider} />
      <span className="truncate">{meta?.label ?? provider}</span>
    </span>
  )
}

export default ProviderBadge
