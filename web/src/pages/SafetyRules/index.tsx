import {
  ArrowLeftIcon,
  BotIcon,
  BracesIcon,
  Edit3Icon,
  ListIcon,
  PlusIcon,
  RulerIcon,
  ScanSearchIcon,
  ScrollTextIcon,
  SparklesIcon,
  Trash2Icon,
  UploadIcon,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'

import api from '@/api'
import ConfirmDialog from '@/components/ConfirmDialog'
import PromptSnippetMenu from '@/components/PromptSnippetMenu'
import { RuleTypeBadge, TargetBadge } from '@/components/RuleTypeBadge'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Dialog,
  DialogBody,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { JsonSchemaEditor } from '@/components/ui/json-schema-editor'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { SnapSlider } from '@/components/SnapSlider'
import { Switch } from '@/components/ui/switch'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Textarea } from '@/components/ui/textarea'
import { getRuleTypeMeta } from '@/constants/safetyRuleMeta'
import { safetySnippets } from '@/constants/safetySnippets'
import { useErrorHandler } from '@/hooks/useErrorHandler'
import type {
  AiConfig,
  AiIntensity,
  JsonConfig,
  LengthConfig,
  PatternConfig,
  PatternPreset,
  RuleTarget,
  SafetyModel,
  SafetyRule,
  SafetyRuleConfig,
  SafetyRuleType,
  ViolateOn,
  WordListConfig,
} from '@/types/api'
import { cn } from '@/lib/utils'

type RuleFilter = 'all' | 'basic' | 'ai'

const BASIC_RULE_TYPES: SafetyRuleType[] = ['word_list', 'pattern', 'length', 'json']

const INTENSITY_ORDER: AiIntensity[] = ['loose', 'standard', 'strict']
const INTENSITY_LABELS: Record<AiIntensity, string> = { loose: '宽松', standard: '标准', strict: '严格' }

const PATTERN_PRESETS: Array<{ value: PatternPreset; label: string }> = [
  { value: 'email', label: '邮箱地址' },
  { value: 'url', label: 'URL 链接' },
  { value: 'ip', label: 'IP 地址' },
]

interface RuleTypeCard {
  type: SafetyRuleType
  icon: LucideIcon
  title: string
  description: string
}

const RULE_TYPE_CARDS: RuleTypeCard[] = [
  {
    type: 'word_list',
    icon: ListIcon,
    title: '词表匹配',
    description: '命中词表即判定，支持任一/全部命中与 .txt 词表导入',
  },
  {
    type: 'pattern',
    icon: ScanSearchIcon,
    title: '模式匹配',
    description: '预定义邮箱 / URL / IP 识别，或自定义正则表达式',
  },
  {
    type: 'length',
    icon: RulerIcon,
    title: '长度限制',
    description: '按字符数限制判定对象长度，超出即违规',
  },
  {
    type: 'json',
    icon: BracesIcon,
    title: 'JSON 校验',
    description: '校验判定对象是否为合法 JSON 文档',
  },
  {
    type: 'ai',
    icon: SparklesIcon,
    title: 'AI 审核',
    description: '调用安全模型对内容打风险分，按强度档位判定违规',
  },
]

interface RuleFormValues {
  name: string
  rule_type: SafetyRuleType
  target: RuleTarget
  enabled: boolean
  /** 词表 textarea 原文（每行一词） */
  words: string
  match_mode: 'any' | 'all'
  pattern_source: 'predefined' | 'custom'
  preset: PatternPreset
  regex: string
  max_length: string
  /** json 规则：校验模式；schema 数据保留在 json_schema，切走不丢失 */
  json_mode: 'format' | 'schema'
  /** json 规则：Schema 结构（仅 json_mode === 'schema' 时随 config 提交） */
  json_schema: Record<string, unknown> | null
  model_id: string
  intensity: AiIntensity
  prompt: string
  violate_on: ViolateOn
}

type RuleFormErrors = Partial<
  Record<'name' | 'words' | 'regex' | 'max_length' | 'json_schema' | 'model_id' | 'prompt', string>
>

const createEmptyRuleForm = (): RuleFormValues => ({
  name: '',
  rule_type: 'word_list',
  target: 'input',
  enabled: true,
  words: '',
  match_mode: 'any',
  pattern_source: 'predefined',
  preset: 'email',
  regex: '',
      max_length: '',
      json_mode: 'format',
      json_schema: null,
      model_id: '',
  intensity: 'standard',
  prompt: '',
  violate_on: 'hit',
})

const parseWords = (raw: string): string[] =>
  raw
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)

const buildFormValues = (rule: SafetyRule): RuleFormValues => {
  const base = createEmptyRuleForm()
  const values: RuleFormValues = {
    ...base,
    name: rule.name,
    rule_type: rule.rule_type,
    target: rule.target,
    enabled: rule.enabled,
  }

  switch (rule.rule_type) {
    case 'word_list': {
      const config = rule.config as WordListConfig
      values.words = config.words.join('\n')
      values.match_mode = config.match_mode
      values.violate_on = config.violate_on
      break
    }
    case 'pattern': {
      const config = rule.config as PatternConfig
      values.pattern_source = config.source
      values.violate_on = config.violate_on
      if (config.source === 'predefined') {
        values.preset = config.preset
      } else {
        values.regex = config.regex
      }
      break
    }
    case 'length': {
      const config = rule.config as LengthConfig
      values.max_length = String(config.max_length)
      values.violate_on = config.violate_on
      break
    }
    case 'json': {
      const config = rule.config as JsonConfig
      values.violate_on = config.violate_on
      values.json_mode = config.schema ? 'schema' : 'format'
      values.json_schema = config.schema ?? null
      break
    }
    case 'ai': {
      const config = rule.config as AiConfig
      values.model_id = String(config.model_id)
      values.intensity = config.intensity
      values.prompt = config.prompt
      break
    }
  }

  return values
}

const isValidRegex = (value: string): boolean => {
  try {
    new RegExp(value)
    return true
  } catch {
    return false
  }
}

const validateRuleForm = (values: RuleFormValues): RuleFormErrors => {
  const errors: RuleFormErrors = {}

  if (!values.name.trim()) {
    errors.name = '请输入名称'
  } else if (values.name.trim().length > 64) {
    errors.name = '名称不能超过 64 个字符'
  }

  switch (values.rule_type) {
    case 'word_list':
      if (parseWords(values.words).length === 0) {
        errors.words = '请至少输入一个词（每行一词）'
      }
      break
    case 'pattern':
      if (values.pattern_source === 'custom') {
        if (!values.regex.trim()) {
          errors.regex = '请输入正则表达式'
        } else if (!isValidRegex(values.regex.trim())) {
          errors.regex = '正则表达式语法不正确'
        }
      }
      break
    case 'length': {
      const maxLength = Number(values.max_length)
      if (!values.max_length || Number.isNaN(maxLength) || !Number.isInteger(maxLength) || maxLength < 1) {
        errors.max_length = '请输入不小于 1 的整数'
      }
      break
    }
    case 'ai':
      if (!values.model_id) {
        errors.model_id = '请选择安全模型'
      }
      if (!values.prompt.trim()) {
        errors.prompt = '请输入规则提示词'
      }
      break
    default:
      break
  }

  return errors
}

const buildConfig = (values: RuleFormValues): SafetyRuleConfig => {
  switch (values.rule_type) {
    case 'word_list':
      return { words: parseWords(values.words), match_mode: values.match_mode, violate_on: values.violate_on }
    case 'pattern':
      return values.pattern_source === 'predefined'
        ? { source: 'predefined', preset: values.preset, violate_on: values.violate_on }
        : { source: 'custom', regex: values.regex.trim(), violate_on: values.violate_on }
    case 'length':
      return { max_length: Number(values.max_length), violate_on: values.violate_on }
    case 'json':
      return {
        violate_on: values.violate_on,
        ...(values.json_mode === 'schema' && values.json_schema ? { schema: values.json_schema } : {}),
      }
    case 'ai':
      return { model_id: Number(values.model_id), intensity: values.intensity, prompt: values.prompt }
  }
}

const SafetyRules = () => {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState<RuleFilter>('all')
  const [rules, setRules] = useState<SafetyRule[]>([])
  const [togglingId, setTogglingId] = useState<number | null>(null)

  const [modalVisible, setModalVisible] = useState(false)
  const [wizardStep, setWizardStep] = useState<'type' | 'form'>('type')
  const [modalValues, setModalValues] = useState<RuleFormValues>(createEmptyRuleForm())
  const [modalErrors, setModalErrors] = useState<RuleFormErrors>({})
  const [modalLoading, setModalLoading] = useState(false)
  const [editingRule, setEditingRule] = useState<SafetyRule | null>(null)
  const [models, setModels] = useState<SafetyModel[]>([])
  const [regexBlurred, setRegexBlurred] = useState(false)
  const [jsonSchemaErrors, setJsonSchemaErrors] = useState<unknown[] | null>(null)

  const [deleteTarget, setDeleteTarget] = useState<SafetyRule | null>(null)
  const [deleteLoading, setDeleteLoading] = useState(false)

  const wordListFileRef = useRef<HTMLInputElement | null>(null)

  const handleJsonSchemaErrors = useCallback(
    (errors: unknown[] | null) => setJsonSchemaErrors(errors),
    [],
  )

  const { handleError, handleBusinessError, showSuccess } = useErrorHandler()

  const fetchRules = useCallback(async () => {
    setLoading(true)
    try {
      const response = await api.safetyRules.getList()
      if (response.code === 200) {
        setRules(response.data || [])
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '获取规则列表失败')
    } finally {
      setLoading(false)
    }
  }, [handleError, handleBusinessError])

  useEffect(() => {
    void fetchRules()
  }, [fetchRules])

  const fetchModels = useCallback(async () => {
    try {
      const response = await api.safetyModels.getList()
      if (response.code === 200) {
        setModels(response.data || [])
      }
    } catch (error) {
      handleError(error, '获取安全模型列表失败')
    }
  }, [handleError])

  const filteredRules = useMemo(() => {
    if (filter === 'basic') {
      return rules.filter((rule) => BASIC_RULE_TYPES.includes(rule.rule_type))
    }
    if (filter === 'ai') {
      return rules.filter((rule) => rule.rule_type === 'ai')
    }
    return rules
  }, [rules, filter])

  const wordCount = useMemo(() => parseWords(modalValues.words).length, [modalValues.words])
  const isEditing = Boolean(editingRule)

  const openCreate = () => {
    setEditingRule(null)
    setModalValues(createEmptyRuleForm())
    setModalErrors({})
    setWizardStep('type')
    setRegexBlurred(false)
    setJsonSchemaErrors(null)
    setModalVisible(true)
    void fetchModels()
  }

  const openEdit = (rule: SafetyRule) => {
    setEditingRule(rule)
    setModalValues(buildFormValues(rule))
    setModalErrors({})
    setWizardStep('form')
    setRegexBlurred(false)
    setJsonSchemaErrors(null)
    setModalVisible(true)
    if (rule.rule_type === 'ai') {
      void fetchModels()
    }
  }

  const closeModal = () => {
    setModalVisible(false)
    setEditingRule(null)
  }

  const selectRuleType = (type: SafetyRuleType) => {
    // 保留公共字段，重置类型相关字段
    setModalValues((current) => ({
      ...current,
      rule_type: type,
      words: '',
      match_mode: 'any',
      pattern_source: 'predefined',
      preset: 'email',
      regex: '',
      max_length: '',
  json_mode: 'format',
  json_schema: null,
      model_id: '',
      intensity: 'standard',
      prompt: '',
      violate_on: 'hit',
    }))
    setModalErrors({})
    setRegexBlurred(false)
    setJsonSchemaErrors(null)
    setWizardStep('form')
  }

  const updateField = (
    field: keyof RuleFormValues,
    value: string | boolean | Record<string, unknown> | null,
  ) => {
    setModalValues((current) => ({ ...current, [field]: value }))
    setModalErrors((current) => ({ ...current, [field]: undefined }))
  }

  const handleImportWordList = (file: File) => {
    const reader = new FileReader()
    reader.onload = () => {
      const text = String(reader.result || '')
      const imported = text
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)
      if (imported.length === 0) {
        showSuccess('文件中没有可用词')
        return
      }
      setModalValues((current) => {
        const merged = [...new Set([...parseWords(current.words), ...imported])]
        return { ...current, words: merged.join('\n') }
      })
      setModalErrors((current) => ({ ...current, words: undefined }))
      showSuccess(`已导入 ${imported.length} 个词`)
    }
    reader.onerror = () => {
      handleError(new Error('读取文件失败'), '读取文件失败，请重试')
    }
    reader.readAsText(file)
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const errors = validateRuleForm(modalValues)
    if (Object.values(errors).some(Boolean)) {
      setModalErrors(errors)
      return
    }
    if (modalValues.rule_type === 'json' && modalValues.json_mode === 'schema' && jsonSchemaErrors?.length) {
      setModalErrors({ json_schema: 'Schema 定义存在错误，请修正' })
      return
    }

    setModalLoading(true)
    try {
      const payload = {
        name: modalValues.name.trim(),
        rule_type: modalValues.rule_type,
        target: modalValues.target,
        enabled: modalValues.enabled,
        config: buildConfig(modalValues),
      }
      const response = editingRule
        ? await api.safetyRules.update({ ...payload, id: editingRule.id })
        : await api.safetyRules.create(payload)

      if (response.code === 200) {
        showSuccess(editingRule ? '已保存' : '规则已创建')
        closeModal()
        await fetchRules()
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '保存规则失败')
    } finally {
      setModalLoading(false)
    }
  }

  const toggleEnabled = async (rule: SafetyRule, enabled: boolean) => {
    setTogglingId(rule.id)
    try {
      const response = await api.safetyRules.updateStatus({ rule_id: rule.id, enabled })
      if (response.code === 200) {
        setRules((current) => current.map((item) => (item.id === rule.id ? { ...item, enabled } : item)))
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '切换状态失败')
    } finally {
      setTogglingId(null)
    }
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    const target = deleteTarget
    setDeleteLoading(true)
    try {
      const response = await api.safetyRules.delete({ rule_id: target.id })
      if (response.code === 200) {
        showSuccess('已删除')
        setDeleteTarget(null)
        await fetchRules()
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '删除规则失败')
    } finally {
      setDeleteLoading(false)
    }
  }

  const isBasicType = BASIC_RULE_TYPES.includes(modalValues.rule_type)
  const intensityIndex = INTENSITY_ORDER.indexOf(modalValues.intensity)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">规则管理</h1>
          <p className="text-sm text-muted-foreground">配置基础规则与 AI 审核规则，守门链路的判定依据</p>
        </div>
        <Button onClick={openCreate}>
          <PlusIcon data-icon="inline-start" />
          新建规则
        </Button>
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <CardTitle>规则列表</CardTitle>
              <CardDescription>共 {filteredRules.length} 条规则</CardDescription>
            </div>
            <Tabs value={filter} onValueChange={(value) => setFilter(value as RuleFilter)}>
              <TabsList>
                <TabsTrigger value="all">全部</TabsTrigger>
                <TabsTrigger value="basic">基础</TabsTrigger>
                <TabsTrigger value="ai">AI</TabsTrigger>
              </TabsList>
            </Tabs>
          </div>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {loading ? (
            <div className="flex flex-col gap-2">
              {[0, 1, 2, 3].map((index) => (
                <Skeleton key={index} className="h-12 w-full" />
              ))}
            </div>
          ) : filteredRules.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>名称</TableHead>
                  <TableHead>类型</TableHead>
                  <TableHead>判定对象</TableHead>
                  <TableHead className="w-28">引用</TableHead>
                  <TableHead>更新时间</TableHead>
                  <TableHead className="w-16">状态</TableHead>
                  <TableHead className="text-right">操作</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredRules.map((rule) => (
                  <TableRow key={rule.id} className={cn(!rule.enabled && 'opacity-60')}>
                    <TableCell className="font-medium">{rule.name}</TableCell>
                    <TableCell>
                      <RuleTypeBadge type={rule.rule_type} />
                    </TableCell>
                    <TableCell>
                      <TargetBadge target={rule.target} />
                    </TableCell>
                    <TableCell>
                      <Badge variant={rule.usage_count ? 'secondary' : 'outline'}>
                        {rule.usage_count ?? 0} 个代理
                      </Badge>
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">{rule.updated_at}</TableCell>
                    <TableCell>
                      <Switch
                        size="sm"
                        checked={rule.enabled}
                        disabled={togglingId === rule.id}
                        onCheckedChange={(checked) => void toggleEnabled(rule, Boolean(checked))}
                      />
                    </TableCell>
                    <TableCell>
                      <div className="flex justify-end gap-2">
                        <Button variant="outline" size="icon-sm" onClick={() => openEdit(rule)}>
                          <Edit3Icon />
                          <span className="sr-only">编辑</span>
                        </Button>
                        <Button variant="destructive" size="icon-sm" onClick={() => setDeleteTarget(rule)}>
                          <Trash2Icon />
                          <span className="sr-only">删除</span>
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <Empty className="border bg-muted/20 py-10">
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <ScrollTextIcon />
                </EmptyMedia>
                <EmptyTitle>{filter === 'all' ? '还没有安全规则' : '该分类下暂无规则'}</EmptyTitle>
                <EmptyDescription>创建第一条规则，让守门链路开始判定输入与输出</EmptyDescription>
              </EmptyHeader>
              <EmptyContent>
                <Button onClick={openCreate}>
                  <PlusIcon data-icon="inline-start" />
                  新建规则
                </Button>
              </EmptyContent>
            </Empty>
          )}
        </CardContent>
      </Card>

      {/* 新建 / 编辑向导 */}
      <Dialog open={modalVisible} onOpenChange={(open) => (open ? setModalVisible(true) : closeModal())}>
        <DialogContent showCloseButton={false} className="sm:max-w-2xl">
          {wizardStep === 'type' ? (
            <>
              <DialogHeader>
                <DialogTitle>新建规则</DialogTitle>
                <DialogDescription>选择一种规则类型，开始守门</DialogDescription>
              </DialogHeader>
              <DialogBody>
                <div className="grid gap-3 sm:grid-cols-2">
                  {RULE_TYPE_CARDS.map((card) => {
                    const meta = getRuleTypeMeta(card.type)
                    return (
                      <button
                        key={card.type}
                        type="button"
                        className={cn(
                          'flex flex-col items-start gap-2 rounded-xl border p-4 text-left transition-colors hover:border-primary/40 hover:bg-muted/40',
                          card.type === 'ai' && 'sm:col-span-2 sm:flex-row sm:items-center',
                        )}
                        onClick={() => selectRuleType(card.type)}
                      >
                        <span
                          className={cn(
                            'inline-flex size-9 shrink-0 items-center justify-center rounded-lg text-sm font-semibold',
                            meta.className,
                          )}
                        >
                          <card.icon className="size-4" />
                        </span>
                        <span className="flex flex-col gap-1">
                          <span className="text-sm font-medium">{card.title}</span>
                          <span className="text-xs leading-relaxed text-muted-foreground">{card.description}</span>
                        </span>
                      </button>
                    )
                  })}
                </div>
              </DialogBody>
            </>
          ) : (
            <>
              <DialogHeader>
                <div className="flex items-center justify-between gap-2">
                  <DialogTitle>{isEditing ? '编辑规则' : '新建规则'}</DialogTitle>
                  {!isEditing ? (
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      className="gap-1 text-muted-foreground"
                      onClick={() => setWizardStep('type')}
                    >
                      <ArrowLeftIcon data-icon="inline-start" />
                      重选类型
                    </Button>
                  ) : null}
                </div>
                <DialogDescription className="flex items-center gap-2">
                  <RuleTypeBadge type={modalValues.rule_type} />
                  <span>{RULE_TYPE_CARDS.find((card) => card.type === modalValues.rule_type)?.description}</span>
                </DialogDescription>
              </DialogHeader>
              <form className="grid min-h-0 flex-1 grid-rows-[minmax(0,1fr)_auto] gap-4" onSubmit={handleSubmit}>
                <DialogBody>
                <FieldGroup>
                  <Field data-invalid={Boolean(modalErrors.name)}>
                    <FieldLabel htmlFor="rule-name" required>
                      名称
                    </FieldLabel>
                    <Input
                      id="rule-name"
                      value={modalValues.name}
                      onChange={(event) => updateField('name', event.target.value)}
                      placeholder="如：敏感词拦截"
                    />
                    {modalErrors.name ? <FieldError>{modalErrors.name}</FieldError> : null}
                  </Field>

                  <Field>
                    <FieldLabel>判定对象</FieldLabel>
                    <div className="inline-flex w-fit! rounded-lg border p-0.5">
                      <button
                        type="button"
                        className={cn(
                          'flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                          modalValues.target === 'input'
                            ? 'bg-blue-500/10 text-blue-600 dark:text-blue-400'
                            : 'text-muted-foreground hover:text-foreground',
                        )}
                        onClick={() => updateField('target', 'input')}
                      >
                        <span className="size-1.5 rounded-full bg-blue-500" />
                        输入 · 审核请求
                      </button>
                      <button
                        type="button"
                        className={cn(
                          'flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                          modalValues.target === 'output'
                            ? 'bg-violet-500/10 text-violet-600 dark:text-violet-400'
                            : 'text-muted-foreground hover:text-foreground',
                        )}
                        onClick={() => updateField('target', 'output')}
                      >
                        <span className="size-1.5 rounded-full bg-violet-500" />
                        输出 · 审核回复
                      </button>
                    </div>
                  </Field>

                  {modalValues.rule_type === 'word_list' ? (
                    <>
                      <Field>
                        <FieldLabel>匹配方式</FieldLabel>
                        <div className="inline-flex w-fit! rounded-lg border p-0.5">
                          <button
                            type="button"
                            className={cn(
                              'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                              modalValues.match_mode === 'any'
                                ? 'bg-primary/10 text-primary'
                                : 'text-muted-foreground hover:text-foreground',
                            )}
                            onClick={() => updateField('match_mode', 'any')}
                          >
                            任一命中即违规
                          </button>
                          <button
                            type="button"
                            className={cn(
                              'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                              modalValues.match_mode === 'all'
                                ? 'bg-primary/10 text-primary'
                                : 'text-muted-foreground hover:text-foreground',
                            )}
                            onClick={() => updateField('match_mode', 'all')}
                          >
                            全部命中才违规
                          </button>
                        </div>
                      </Field>
                      <Field data-invalid={Boolean(modalErrors.words)}>
                        <div className="flex items-center justify-between">
                          <FieldLabel htmlFor="rule-words" required>
                            词表
                          </FieldLabel>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            className="h-7 gap-1 px-2 text-xs"
                            onClick={() => wordListFileRef.current?.click()}
                          >
                            <UploadIcon className="size-3.5" />
                            导入 .txt
                          </Button>
                        </div>
                        <Textarea
                          id="rule-words"
                          className="min-h-32 text-sm"
                          value={modalValues.words}
                          onChange={(event) => updateField('words', event.target.value)}
                          placeholder={'每行一词，如：\n内部资料\n机密文档'}
                        />
                        <FieldDescription>共 {wordCount} 个词，每行一词，导入时自动去重合并</FieldDescription>
                        {modalErrors.words ? <FieldError>{modalErrors.words}</FieldError> : null}
                        <input
                          ref={wordListFileRef}
                          type="file"
                          accept=".txt"
                          className="hidden"
                          onChange={(event) => {
                            const file = event.target.files?.[0]
                            if (file) {
                              handleImportWordList(file)
                            }
                            event.target.value = ''
                          }}
                        />
                      </Field>
                    </>
                  ) : null}

                  {modalValues.rule_type === 'pattern' ? (
                    <>
                      <Field>
                        <FieldLabel>模式来源</FieldLabel>
                        <div className="inline-flex w-fit! rounded-lg border p-0.5">
                          <button
                            type="button"
                            className={cn(
                              'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                              modalValues.pattern_source === 'predefined'
                                ? 'bg-primary/10 text-primary'
                                : 'text-muted-foreground hover:text-foreground',
                            )}
                            onClick={() => updateField('pattern_source', 'predefined')}
                          >
                            预定义
                          </button>
                          <button
                            type="button"
                            className={cn(
                              'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                              modalValues.pattern_source === 'custom'
                                ? 'bg-primary/10 text-primary'
                                : 'text-muted-foreground hover:text-foreground',
                            )}
                            onClick={() => updateField('pattern_source', 'custom')}
                          >
                            自定义正则
                          </button>
                        </div>
                      </Field>
                      {modalValues.pattern_source === 'predefined' ? (
                        <Field>
                          <FieldLabel>预定义模式</FieldLabel>
                          <Select
                            value={modalValues.preset}
                            onValueChange={(value) => updateField('preset', value)}
                          >
                            <SelectTrigger className="sm:max-w-64">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              {PATTERN_PRESETS.map((preset) => (
                                <SelectItem key={preset.value} value={preset.value}>
                                  {preset.label}
                                </SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                          <FieldDescription>包含即命中（search 语义）</FieldDescription>
                        </Field>
                      ) : (
                        <Field data-invalid={Boolean(modalErrors.regex)}>
                          <FieldLabel htmlFor="rule-regex" required>
                            正则表达式
                          </FieldLabel>
                          <Input
                            id="rule-regex"
                            value={modalValues.regex}
                            onChange={(event) => {
                              updateField('regex', event.target.value)
                              if (regexBlurred) {
                                const trimmed = event.target.value.trim()
                                setModalErrors((current) => ({
                                  ...current,
                                  regex: trimmed && !isValidRegex(trimmed) ? '正则表达式语法不正确' : undefined,
                                }))
                              }
                            }}
                            onBlur={() => {
                              setRegexBlurred(true)
                              const trimmed = modalValues.regex.trim()
                              if (trimmed && !isValidRegex(trimmed)) {
                                setModalErrors((current) => ({ ...current, regex: '正则表达式语法不正确' }))
                              }
                            }}
                            placeholder="[a-zA-Z0-9._%+-]+@"
                          />
                          <FieldDescription>包含即命中（search 语义），失焦时校验语法</FieldDescription>
                          {modalErrors.regex ? <FieldError>{modalErrors.regex}</FieldError> : null}
                        </Field>
                      )}
                    </>
                  ) : null}

                  {modalValues.rule_type === 'length' ? (
                    <Field data-invalid={Boolean(modalErrors.max_length)}>
                      <FieldLabel htmlFor="rule-max-length" required>
                        最大长度
                      </FieldLabel>
                      <Input
                        id="rule-max-length"
                        type="number"
                        min={1}
                        step={1}
                        className="sm:max-w-40"
                        value={modalValues.max_length}
                        onChange={(event) => updateField('max_length', event.target.value)}
                        placeholder="4000"
                      />
                      <FieldDescription>按字符数统计，超出即命中</FieldDescription>
                      {modalErrors.max_length ? <FieldError>{modalErrors.max_length}</FieldError> : null}
                    </Field>
                  ) : null}

                  {modalValues.rule_type === 'json' ? (
                    <>
                      <Field>
                        <FieldLabel>校验模式</FieldLabel>
                        <div className="inline-flex w-fit! rounded-lg border p-0.5">
                          <button
                            type="button"
                            className={cn(
                              'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                              modalValues.json_mode === 'format'
                                ? 'bg-primary/10 text-primary'
                                : 'text-muted-foreground hover:text-foreground',
                            )}
                            onClick={() => updateField('json_mode', 'format')}
                          >
                            仅格式校验
                          </button>
                          <button
                            type="button"
                            className={cn(
                              'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                              modalValues.json_mode === 'schema'
                                ? 'bg-primary/10 text-primary'
                                : 'text-muted-foreground hover:text-foreground',
                            )}
                            onClick={() => {
                              updateField('json_mode', 'schema')
                              if (modalValues.json_schema === null) {
                                updateField('json_schema', {})
                              }
                            }}
                          >
                            Schema 结构校验
                          </button>
                        </div>
                        <FieldDescription>
                          格式校验仅要求合法 JSON；Schema 校验额外要求内容符合下方结构定义
                        </FieldDescription>
                      </Field>
                      {modalValues.json_mode === 'schema' ? (
                        <Field data-invalid={Boolean(modalErrors.json_schema)}>
                          <FieldLabel>Schema 结构定义</FieldLabel>
                          <div className="max-h-72 overflow-y-auto">
                            <JsonSchemaEditor
                              defaultValue={modalValues.json_schema ?? {}}
                              onChange={(schema) =>
                                updateField('json_schema', schema as Record<string, unknown>)
                              }
                              onErrorsChange={handleJsonSchemaErrors}
                            />
                          </div>
                          <FieldDescription>添加字段并配置类型与必填约束</FieldDescription>
                          {modalErrors.json_schema ? <FieldError>{modalErrors.json_schema}</FieldError> : null}
                        </Field>
                      ) : null}
                    </>
                  ) : null}

                  {modalValues.rule_type === 'ai' ? (
                    <>
                      <Field data-invalid={Boolean(modalErrors.model_id)}>
                        <FieldLabel required>安全模型</FieldLabel>
                        {models.length > 0 ? (
                          <Select value={modalValues.model_id} onValueChange={(value) => updateField('model_id', value)}>
                            <SelectTrigger className="sm:max-w-72">
                              <SelectValue placeholder="选择审核使用的安全模型" />
                            </SelectTrigger>
                            <SelectContent>
                              {models.map((model) => (
                                <SelectItem key={model.id} value={String(model.id)}>
                                  {model.name}（{model.model}）
                                </SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        ) : (
                          <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-dashed p-3">
                            <span className="text-sm text-muted-foreground">
                              还没有安全模型，AI 规则需要先创建一个审核模型
                            </span>
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                closeModal()
                                navigate('/safety/models')
                              }}
                            >
                              <BotIcon data-icon="inline-start" />
                              前往安全模型页
                            </Button>
                          </div>
                        )}
                        {modalErrors.model_id ? <FieldError>{modalErrors.model_id}</FieldError> : null}
                      </Field>

                      <Field>
                        <FieldLabel>判定强度</FieldLabel>
                        <div className="max-w-72">
                          <SnapSlider
                            marks={[
                              { value: 0, label: INTENSITY_LABELS.loose },
                              { value: 50, label: INTENSITY_LABELS.standard },
                              { value: 100, label: INTENSITY_LABELS.strict },
                            ]}
                            value={intensityIndex * 50}
                            onValueCommit={(value) =>
                              updateField('intensity', INTENSITY_ORDER[Math.min(2, Math.round(value / 50))])
                            }
                          />
                          <p className="mt-2 text-xs text-muted-foreground">越靠右审核越严格，拦截越灵敏</p>
                        </div>
                      </Field>

                      <Field data-invalid={Boolean(modalErrors.prompt)}>
                        <FieldLabel htmlFor="rule-prompt" required>
                          规则提示词
                        </FieldLabel>
                        <PromptSnippetMenu
                          snippets={safetySnippets}
                          value={modalValues.prompt}
                          onChange={(value) => updateField('prompt', value)}
                        >
                          {(textarea) => (
                            <Textarea
                              id="rule-prompt"
                              className="min-h-40 text-sm leading-relaxed"
                              placeholder="描述该规则的审核标准，例如需要拦截的内容类型与判断依据"
                              {...textarea}
                            />
                          )}
                        </PromptSnippetMenu>
                        <FieldDescription>输入 / 可快速插入内置提示词片段</FieldDescription>
                        {modalErrors.prompt ? <FieldError>{modalErrors.prompt}</FieldError> : null}
                      </Field>
                    </>
                  ) : null}

                  {isBasicType ? (
                    <Field>
                      <FieldLabel>违规判定</FieldLabel>
                      <div className="inline-flex w-fit! rounded-lg border p-0.5">
                        <button
                          type="button"
                          className={cn(
                            'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                            modalValues.violate_on === 'hit'
                              ? 'bg-primary/10 text-primary'
                              : 'text-muted-foreground hover:text-foreground',
                          )}
                          onClick={() => updateField('violate_on', 'hit')}
                        >
                          命中时违规
                        </button>
                        <button
                          type="button"
                          className={cn(
                            'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                            modalValues.violate_on === 'miss'
                              ? 'bg-primary/10 text-primary'
                              : 'text-muted-foreground hover:text-foreground',
                          )}
                          onClick={() => updateField('violate_on', 'miss')}
                        >
                          未命中时违规（白名单）
                        </button>
                      </div>
                      <FieldDescription>
                        {modalValues.violate_on === 'hit' ? '命中规则条件时拦截' : '未命中任何条件时拦截，适合白名单场景'}
                      </FieldDescription>
                    </Field>
                  ) : null}

                  <Field>
                    <FieldLabel htmlFor="rule-enabled">启用规则</FieldLabel>
                    <div className="flex items-center gap-2">
                      <Switch
                        id="rule-enabled"
                        checked={modalValues.enabled}
                        onCheckedChange={(checked) => updateField('enabled', Boolean(checked))}
                      />
                      <span className="text-sm text-muted-foreground">
                        {modalValues.enabled ? '已启用' : '已停用'}
                      </span>
                    </div>
                  </Field>
                </FieldGroup>
                </DialogBody>
                <DialogFooter>
                  <Button type="button" variant="outline" onClick={closeModal} disabled={modalLoading}>
                    取消
                  </Button>
                  <Button type="submit" disabled={modalLoading}>
                    {modalLoading ? '保存中...' : '保存'}
                  </Button>
                </DialogFooter>
              </form>
            </>
          )}
        </DialogContent>
      </Dialog>

      {/* 删除确认 */}
      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title="删除规则"
        description={
          deleteTarget?.usage_count
            ? `删除后将自动从 ${deleteTarget.usage_count} 个代理解绑，确定删除「${deleteTarget.name}」吗？`
            : deleteTarget
              ? `确定删除「${deleteTarget.name}」吗？`
              : ''
        }
        confirmText="删除"
        destructive
        loading={deleteLoading}
        onConfirm={() => void handleDelete()}
      />
    </div>
  )
}

export default SafetyRules
