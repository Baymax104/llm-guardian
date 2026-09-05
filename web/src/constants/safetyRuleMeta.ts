import type { RuleTarget, SafetyRuleType } from '@/types/api'

/**
 * 安全规则类型展示元数据（UI 设计 1.0 定稿配色）：
 * 词表 indigo / 模式 cyan / 长度 amber / JSON teal / AI violet；
 * 判定对象：输入 blue / 输出 violet。
 */
export interface RuleTypeMeta {
  label: string
  /** badge 底色（tailwind class） */
  className: string
}

export const RULE_TYPE_META: Record<SafetyRuleType, RuleTypeMeta> = {
  word_list: { label: '词表匹配', className: 'bg-indigo-500/10 text-indigo-600 dark:text-indigo-400' },
  pattern: { label: '模式匹配', className: 'bg-cyan-500/10 text-cyan-600 dark:text-cyan-400' },
  length: { label: '长度限制', className: 'bg-amber-500/10 text-amber-600 dark:text-amber-400' },
  json: { label: 'JSON 校验', className: 'bg-teal-500/10 text-teal-600 dark:text-teal-400' },
  ai: { label: 'AI 审核', className: 'bg-violet-500/10 text-violet-600 dark:text-violet-400' },
}

export const RULE_TARGET_META: Record<RuleTarget, RuleTypeMeta> = {
  input: { label: '输入', className: 'bg-blue-500/10 text-blue-600 dark:text-blue-400' },
  output: { label: '输出', className: 'bg-violet-500/10 text-violet-600 dark:text-violet-400' },
}

export const getRuleTypeMeta = (type: SafetyRuleType): RuleTypeMeta =>
  RULE_TYPE_META[type] ?? { label: String(type), className: 'bg-muted text-muted-foreground' }

export const getRuleTargetMeta = (target: RuleTarget): RuleTypeMeta =>
  RULE_TARGET_META[target] ?? { label: String(target), className: 'bg-muted text-muted-foreground' }
