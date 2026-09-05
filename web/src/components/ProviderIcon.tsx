import { BlocksIcon } from 'lucide-react'

import { getProvider, type ProviderIconDefinition } from '@/constants/llmProviders'
import { cn } from '@/lib/utils'

interface ProviderIconProps {
  provider: string
  className?: string
}

const fallbackIcon: ProviderIconDefinition = {
  kind: 'lucide',
  name: 'blocks',
  className: 'size-[19px]',
}

/** 统一渲染官方供应商资源，以及自定义/未知供应商的固定兜底图标。 */
const ProviderIcon = ({ provider, className }: ProviderIconProps) => {
  const icon = getProvider(provider)?.icon ?? fallbackIcon

  return (
    <span
      aria-hidden="true"
      className={cn('inline-flex size-6 shrink-0 items-center justify-center', className)}
    >
      {icon.kind === 'asset' ? (
        <>
          <img
            src={icon.lightSrc}
            alt=""
            className={cn('object-contain', icon.darkSrc && 'dark:hidden', icon.className)}
          />
          {icon.darkSrc ? (
            <img src={icon.darkSrc} alt="" className={cn('hidden object-contain dark:block', icon.className)} />
          ) : null}
        </>
      ) : (
        <BlocksIcon className={cn('text-muted-foreground', icon.className)} strokeWidth={1.8} />
      )}
    </span>
  )
}

export default ProviderIcon
