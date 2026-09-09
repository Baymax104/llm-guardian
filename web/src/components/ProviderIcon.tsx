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
}

/** 统一渲染官方供应商资源，以及自定义/未知供应商的固定兜底图标。 */
const ProviderIcon = ({ provider, className }: ProviderIconProps) => {
  const icon = getProvider(provider)?.icon ?? fallbackIcon

  return (
    <span
      aria-hidden="true"
      className={cn('inline-flex size-6 shrink-0 items-center justify-center text-foreground', className)}
    >
      {icon.kind === 'asset' ? (
        // 官方 SVG 均为 viewBox 24x24；彩色变体（Kimi/DeepSeek）自带品牌色 fill，
        // 单色变体（OpenAI/Z.ai）fill=currentColor，内联渲染以继承主题前景色。
        <span
          className="[&_svg]:size-5! [&_svg]:shrink-0"
          dangerouslySetInnerHTML={{ __html: icon.src }}
        />
      ) : (
        <BlocksIcon className="size-[19px] text-muted-foreground" strokeWidth={1.8} />
      )}
    </span>
  )
}

export default ProviderIcon
