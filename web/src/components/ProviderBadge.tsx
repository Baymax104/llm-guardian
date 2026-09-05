import { getProvider } from '@/constants/llmProviders'
import { cn } from '@/lib/utils'

interface ProviderBadgeProps {
  provider: string
  className?: string
}

/** 模型提供商缩写徽标 + 名称（代理管理与安全模型页共用） */
const ProviderBadge = ({ provider, className }: ProviderBadgeProps) => {
  const meta = getProvider(provider)

  return (
    <span className={cn('inline-flex items-center gap-2', className)}>
      <span
        aria-hidden="true"
        className={cn(
          'inline-flex size-6 shrink-0 items-center justify-center rounded-full text-[10px] font-semibold',
          meta?.badgeClass ?? 'bg-muted text-muted-foreground',
        )}
      >
        {meta?.short ?? provider.slice(0, 2).toUpperCase()}
      </span>
      <span className="truncate">{meta?.label ?? provider}</span>
    </span>
  )
}

export default ProviderBadge
