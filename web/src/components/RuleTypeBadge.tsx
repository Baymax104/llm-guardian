import { getRuleTargetMeta, getRuleTypeMeta } from '@/constants/safetyRuleMeta'
import { cn } from '@/lib/utils'
import type { RuleTarget, SafetyRuleType } from '@/types/api'

interface RuleTypeBadgeProps {
  type: SafetyRuleType
  className?: string
}

/** 规则类型 badge（词表 indigo/模式 cyan/长度 amber/JSON teal/AI violet） */
export const RuleTypeBadge = ({ type, className }: RuleTypeBadgeProps) => {
  const meta = getRuleTypeMeta(type)
  return (
    <span
      className={cn(
        'inline-flex shrink-0 items-center rounded-md px-1.5 py-0.5 text-xs font-medium',
        meta.className,
        className,
      )}
    >
      {meta.label}
    </span>
  )
}

interface TargetBadgeProps {
  target: RuleTarget
  className?: string
}

/** 判定对象 badge（输入 blue / 输出 violet） */
export const TargetBadge = ({ target, className }: TargetBadgeProps) => {
  const meta = getRuleTargetMeta(target)
  return (
    <span
      className={cn(
        'inline-flex shrink-0 items-center rounded-md px-1.5 py-0.5 text-xs font-medium',
        meta.className,
        className,
      )}
    >
      {meta.label}
    </span>
  )
}
