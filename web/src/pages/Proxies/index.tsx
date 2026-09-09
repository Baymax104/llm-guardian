import {
  CopyIcon,
  CpuIcon,
  Edit3Icon,
  InfoIcon,
  ListChecksIcon,
  MoveRightIcon,
  PlusIcon,
  Trash2Icon,
  UserIcon,
  WaypointsIcon,
} from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import api from '@/api'
import ProviderBadge from '@/components/ProviderBadge'
import ConfirmDialog from '@/components/ConfirmDialog'
import { RuleTypeBadge } from '@/components/RuleTypeBadge'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet'
import { Skeleton } from '@/components/ui/skeleton'
import { Switch } from '@/components/ui/switch'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { CUSTOM_PROVIDER_KEY, getProvider, llmProviders } from '@/constants/llmProviders'
import { useErrorHandler } from '@/hooks/useErrorHandler'
import { useAppMeta } from '@/hooks/useAppMeta'
import type { ProxyConfig, SafetyRule } from '@/types/api'
import { cn } from '@/lib/utils'

const SLUG_PATTERN = /^[a-zA-Z0-9_-]{2,64}$/

const PROXY_ENDPOINT_PATH = '/proxy/v1/chat/completions'

interface ProxyFormValues {
  name: string
  slug: string
  provider: string
  base_url: string
  api_key: string
  upstream_model: string
  enabled: boolean
}

type ProxyFormErrors = Partial<Record<'name' | 'slug' | 'base_url' | 'api_key' | 'upstream_model', string>>

const createEmptyProxyForm = (): ProxyFormValues => ({
  name: '',
  slug: '',
  provider: 'openai',
  base_url: getProvider('openai')?.baseUrl ?? '',
  api_key: '',
  upstream_model: '',
  enabled: true,
})

const validateProxyForm = (values: ProxyFormValues, editing: boolean): ProxyFormErrors => {
  const errors: ProxyFormErrors = {}

  if (!values.name.trim()) {
    errors.name = '请输入名称'
  }

  if (!values.slug.trim()) {
    errors.slug = '请输入调用标识'
  } else if (!SLUG_PATTERN.test(values.slug.trim())) {
    errors.slug = '仅支持字母、数字、下划线与短横线，长度 2-64'
  }

  if (values.provider === CUSTOM_PROVIDER_KEY) {
    if (!values.base_url.trim()) {
      errors.base_url = '请输入 Base URL'
    } else if (!isValidUrl(values.base_url.trim())) {
      errors.base_url = 'URL 格式不正确'
    }
  }

  if (!editing && !values.api_key.trim()) {
    errors.api_key = '请输入模型 API Key'
  }

  if (!values.upstream_model.trim()) {
    errors.upstream_model = '请输入模型 ID'
  }

  return errors
}

const isValidUrl = (value: string): boolean => {
  try {
    new URL(value)
    return true
  } catch {
    return false
  }
}

/** 单行可复制代码块：复制按钮内嵌在代码块右侧，超长内容在块内横向滚动 */
const CopyableCode = ({
  value,
  label,
  onCopy,
}: {
  value: string
  label: string
  onCopy: (text: string) => void
}) => (
  <div className="relative min-w-0">
    <code className="block overflow-x-auto rounded bg-muted py-1.5 pl-2 pr-9 font-mono text-xs whitespace-nowrap">
      {value}
    </code>
    <Button
      type="button"
      variant="ghost"
      size="icon-sm"
      className="absolute top-1/2 right-0.5 -translate-y-1/2"
      onClick={() => onCopy(value)}
    >
      <CopyIcon />
      <span className="sr-only">复制{label}</span>
    </Button>
  </div>
)

/** 守门链路图示：调用方 → 输入规则 → 上游模型 → 输出规则 → 调用方 */
const GateDiagram = () => {  const nodeClass = 'inline-flex items-center gap-1.5 rounded-md border bg-background px-2 py-1'
  return (
    <div className="rounded-lg border bg-muted/30 p-3">
      <div className="mb-2 text-xs font-medium text-muted-foreground">守门链路</div>
      <div className="flex flex-wrap items-center gap-1.5 text-xs">
        <span className={cn(nodeClass, 'text-muted-foreground')}>
          <UserIcon className="size-3.5" />
          调用方
        </span>
        <MoveRightIcon className="size-3.5 text-muted-foreground" />
        <span className={cn(nodeClass, 'border-blue-500/40')}>
          <span className="size-1.5 rounded-full bg-blue-500" />
          输入规则
        </span>
        <MoveRightIcon className="size-3.5 text-muted-foreground" />
        <span className={cn(nodeClass, 'border-primary/40')}>
          <CpuIcon className="size-3.5" />
          上游模型
        </span>
        <MoveRightIcon className="size-3.5 text-muted-foreground" />
        <span className={cn(nodeClass, 'border-violet-500/40')}>
          <span className="size-1.5 rounded-full bg-violet-500" />
          输出规则
        </span>
        <MoveRightIcon className="size-3.5 text-muted-foreground" />
        <span className={cn(nodeClass, 'text-muted-foreground')}>
          <UserIcon className="size-3.5" />
          调用方
        </span>
      </div>
    </div>
  )
}

const Proxies = () => {
  const [loading, setLoading] = useState(true)
  const [proxies, setProxies] = useState<ProxyConfig[]>([])
  const [togglingId, setTogglingId] = useState<number | null>(null)

  const [modalVisible, setModalVisible] = useState(false)
  const [modalValues, setModalValues] = useState<ProxyFormValues>(createEmptyProxyForm())
  const [modalErrors, setModalErrors] = useState<ProxyFormErrors>({})
  const [modalLoading, setModalLoading] = useState(false)
  const [editingProxy, setEditingProxy] = useState<ProxyConfig | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<ProxyConfig | null>(null)
  const [deleteLoading, setDeleteLoading] = useState(false)
  const [accessTarget, setAccessTarget] = useState<ProxyConfig | null>(null)

  const [bindingTarget, setBindingTarget] = useState<ProxyConfig | null>(null)
  const [bindingRules, setBindingRules] = useState<SafetyRule[]>([])
  const [bindingLoading, setBindingLoading] = useState(false)
  const [bindingSaving, setBindingSaving] = useState(false)
  const [selectedRuleIds, setSelectedRuleIds] = useState<Set<number>>(new Set())

  const { handleError, handleBusinessError, showSuccess } = useErrorHandler()
  const appMeta = useAppMeta()

  const fetchProxies = useCallback(async () => {
    setLoading(true)
    try {
      const response = await api.proxies.getList()
      if (response.code === 200) {
        setProxies(response.data || [])
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '获取代理列表失败')
    } finally {
      setLoading(false)
    }
  }, [handleError, handleBusinessError])

  useEffect(() => {
    void fetchProxies()
  }, [fetchProxies])

  const copyText = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text)
      showSuccess('已复制')
    } catch (error) {
      handleError(error, '复制失败，请手动复制')
    }
  }

  const openModal = (proxy: ProxyConfig | null) => {
    setEditingProxy(proxy)
    setModalErrors({})
    if (proxy) {
      setModalValues({
        name: proxy.name,
        slug: proxy.slug,
        provider: proxy.provider,
        base_url: proxy.base_url,
        api_key: '',
        upstream_model: proxy.upstream_model,
        enabled: proxy.enabled,
      })
    } else {
      setModalValues(createEmptyProxyForm())
    }
    setModalVisible(true)
  }

  const closeModal = () => {
    setModalVisible(false)
    setEditingProxy(null)
  }

  const updateModalField = (field: keyof ProxyFormValues, value: string | boolean) => {
    setModalValues((current) => ({ ...current, [field]: value }))
    setModalErrors((current) => ({ ...current, [field]: undefined }))
  }

  const handleProviderChange = (value: string) => {
    const presetUrl = value === CUSTOM_PROVIDER_KEY ? '' : getProvider(value)?.baseUrl ?? ''
    setModalValues((current) => ({ ...current, provider: value, base_url: presetUrl }))
    setModalErrors((current) => ({ ...current, base_url: undefined }))
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const errors = validateProxyForm(modalValues, Boolean(editingProxy))
    if (Object.values(errors).some(Boolean)) {
      setModalErrors(errors)
      return
    }

    setModalLoading(true)
    try {
      const basePayload = {
        name: modalValues.name.trim(),
        slug: modalValues.slug.trim(),
        provider: modalValues.provider,
        base_url: modalValues.base_url.trim(),
        upstream_model: modalValues.upstream_model.trim(),
        enabled: modalValues.enabled,
      }
      const nextApiKey = modalValues.api_key.trim()
      const needsKey = !editingProxy || nextApiKey !== ''

      const response = editingProxy
        ? await api.proxies.update({
            ...basePayload,
            ...(needsKey ? { upstream_api_key: nextApiKey } : {}),
            id: editingProxy.id,
          })
        : await api.proxies.create({ ...basePayload, upstream_api_key: nextApiKey })

      if (response.code === 200) {
        showSuccess(editingProxy ? '已保存' : '代理已创建')
        closeModal()
        await fetchProxies()
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '保存代理失败')
    } finally {
      setModalLoading(false)
    }
  }

  const toggleEnabled = async (proxy: ProxyConfig, enabled: boolean) => {
    setTogglingId(proxy.id)
    try {
      const response = await api.proxies.updateStatus({ proxy_id: proxy.id, enabled })
      if (response.code === 200) {
        setProxies((current) => current.map((item) => (item.id === proxy.id ? { ...item, enabled } : item)))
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
      const response = await api.proxies.delete({ proxy_id: target.id })
      if (response.code === 200) {
        showSuccess('已删除')
        setDeleteTarget(null)
        await fetchProxies()
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '删除代理失败')
    } finally {
      setDeleteLoading(false)
    }
  }

  const openBindings = async (proxy: ProxyConfig) => {
    setBindingTarget(proxy)
    setSelectedRuleIds(new Set())
    setBindingLoading(true)
    try {
      const [rulesResponse, bindingsResponse] = await Promise.all([
        api.safetyRules.getList(),
        api.proxies.getBindings(proxy.id),
      ])
      if (rulesResponse.code === 200) {
        setBindingRules(rulesResponse.data || [])
      }
      if (bindingsResponse.code === 200 && bindingsResponse.data) {
        setSelectedRuleIds(new Set(bindingsResponse.data.rule_ids || []))
      }
    } catch (error) {
      handleError(error, '获取规则列表失败')
    } finally {
      setBindingLoading(false)
    }
  }

  const toggleRule = (ruleId: number) => {
    setSelectedRuleIds((current) => {
      const next = new Set(current)
      if (next.has(ruleId)) {
        next.delete(ruleId)
      } else {
        next.add(ruleId)
      }
      return next
    })
  }

  const saveBindings = async () => {
    if (!bindingTarget) return
    setBindingSaving(true)
    try {
      const response = await api.proxies.updateBindings({
        proxy_id: bindingTarget.id,
        rule_ids: [...selectedRuleIds],
      })
      if (response.code === 200) {
        showSuccess('已保存')
        setBindingTarget(null)
        await fetchProxies()
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '保存绑定失败')
    } finally {
      setBindingSaving(false)
    }
  }

  const inputRules = bindingRules.filter((rule) => rule.target === 'input')
  const outputRules = bindingRules.filter((rule) => rule.target === 'output')
  const isCustomProvider = modalValues.provider === CUSTOM_PROVIDER_KEY
  // 代理网关对外地址：管理员在系统设置-应用标识中配置；留空时回退前端页面 origin
  const proxyOrigin = (appMeta.proxy_base_url || window.location.origin).replace(/\/+$/, '')
  const endpointUrl = `${proxyOrigin}${PROXY_ENDPOINT_PATH}`
  const accessCurl = accessTarget
    ? [
        `curl ${endpointUrl} \\`,
        `  -H "Content-Type: application/json" \\`,
        `  -H "Authorization: Bearer <你的 API Key>" \\`,
        `  -d '{"model": "${accessTarget.slug}", "messages": [{"role": "user", "content": "你好"}]}'`,
      ].join('\n')
    : ''

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">代理管理</h1>
          <p className="text-sm text-muted-foreground">配置上游 LLM，把模型调用接入守门链路</p>
        </div>
        <Button onClick={() => openModal(null)}>
          <PlusIcon data-icon="inline-start" />
          新建代理
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>代理列表</CardTitle>
          <CardDescription>共 {proxies.length} 个代理</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {loading ? (
            <div className="flex flex-col gap-2">
              {[0, 1, 2].map((index) => (
                <Skeleton key={index} className="h-12 w-full" />
              ))}
            </div>
          ) : proxies.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>名称</TableHead>
                  <TableHead>调用标识</TableHead>
                  <TableHead>模型提供商</TableHead>
                  <TableHead>模型 ID</TableHead>
                  <TableHead className="w-20">规则数</TableHead>
                  <TableHead>更新时间</TableHead>
                  <TableHead className="w-16">状态</TableHead>
                  <TableHead className="text-right">操作</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {proxies.map((proxy) => (
                  <TableRow key={proxy.id} className={cn(!proxy.enabled && 'opacity-60')}>
                    <TableCell className="font-medium">{proxy.name}</TableCell>
                    <TableCell>
                      <span className="inline-flex items-center gap-1">
                        <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">{proxy.slug}</code>
                        <Button
                          variant="ghost"
                          size="icon-sm"
                          onClick={() => void copyText(proxy.slug)}
                        >
                          <CopyIcon />
                          <span className="sr-only">复制调用标识</span>
                        </Button>
                      </span>
                    </TableCell>
                    <TableCell>
                      <ProviderBadge provider={proxy.provider} />
                    </TableCell>
                    <TableCell>
                      {proxy.upstream_model || '-'}
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">{proxy.rule_count ?? 0} 条</Badge>
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">{proxy.updated_at}</TableCell>
                    <TableCell>
                      <Switch
                        size="sm"
                        checked={proxy.enabled}
                        disabled={togglingId === proxy.id}
                        onCheckedChange={(checked) => void toggleEnabled(proxy, Boolean(checked))}
                      />
                    </TableCell>
                    <TableCell>
                      <div className="flex justify-end gap-2">
                        <Button variant="outline" size="icon-sm" onClick={() => setAccessTarget(proxy)}>
                          <InfoIcon />
                          <span className="sr-only">接入信息</span>
                        </Button>
                        <Button variant="outline" size="icon-sm" title="规则配置" onClick={() => void openBindings(proxy)}>
                          <ListChecksIcon />
                          <span className="sr-only">规则配置</span>
                        </Button>
                        <Button variant="outline" size="icon-sm" onClick={() => openModal(proxy)}>
                          <Edit3Icon />
                          <span className="sr-only">编辑</span>
                        </Button>
                        <Button variant="destructive" size="icon-sm" onClick={() => setDeleteTarget(proxy)}>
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
                  <WaypointsIcon />
                </EmptyMedia>
                <EmptyTitle>还没有代理</EmptyTitle>
                <EmptyDescription>创建第一个代理，把上游模型接入守门链路</EmptyDescription>
              </EmptyHeader>
              <EmptyContent>
                <Button onClick={() => openModal(null)}>
                  <PlusIcon data-icon="inline-start" />
                  新建代理
                </Button>
              </EmptyContent>
            </Empty>
          )}
        </CardContent>
      </Card>

      {/* 新建 / 编辑弹窗 */}
      <Dialog open={modalVisible} onOpenChange={(open) => (open ? setModalVisible(true) : closeModal())}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>{editingProxy ? '编辑代理' : '新建代理'}</DialogTitle>
            <DialogDescription>
              {editingProxy ? '修改代理配置，密钥留空表示保持不变' : '接入一个 OpenAI 兼容的上游模型'}
            </DialogDescription>
          </DialogHeader>
          <form className="grid min-h-0 flex-1 grid-rows-[minmax(0,1fr)_auto] gap-4" onSubmit={handleSubmit}>
            <DialogBody>
            <FieldGroup>
              <Field data-invalid={Boolean(modalErrors.name)}>
                <FieldLabel htmlFor="proxy-name" required>
                  名称
                </FieldLabel>
                <Input
                  id="proxy-name"
                  value={modalValues.name}
                  onChange={(event) => updateModalField('name', event.target.value)}
                  placeholder="如：主力代理"
                />
                {modalErrors.name ? <FieldError>{modalErrors.name}</FieldError> : null}
              </Field>

              <Field data-invalid={Boolean(modalErrors.slug)}>
                <FieldLabel htmlFor="proxy-slug" required>
                  调用标识
                </FieldLabel>
                <Input
                  id="proxy-slug"
                  value={modalValues.slug}
                  onChange={(event) => updateModalField('slug', event.target.value)}
                  placeholder="如：gpt-4o"
                />
                <FieldDescription>调用方请求体 model 参数的取值，用户内唯一</FieldDescription>
                {modalErrors.slug ? <FieldError>{modalErrors.slug}</FieldError> : null}
              </Field>

              <Field>
                <FieldLabel>模型提供商</FieldLabel>
                <Select value={modalValues.provider} onValueChange={handleProviderChange}>
                  <SelectTrigger>
                    <SelectValue>
                      <ProviderBadge provider={modalValues.provider} />
                    </SelectValue>
                  </SelectTrigger>
                  <SelectContent>
                    {llmProviders.map((provider) => (
                      <SelectItem key={provider.key} value={provider.key} textValue={provider.label}>
                        <ProviderBadge provider={provider.key} />
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </Field>

              <Field data-invalid={Boolean(modalErrors.base_url)}>
                <FieldLabel htmlFor="proxy-base-url" required>
                  Base URL
                </FieldLabel>
                <Input
                  id="proxy-base-url"
                  value={modalValues.base_url}
                  onChange={(event) => updateModalField('base_url', event.target.value)}
                  placeholder="https://..."
                />
                <FieldDescription>
                  {isCustomProvider ? '自定义提供商需输入完整的 OpenAI 兼容地址' : '由所选提供商预填充，可按需修改'}
                </FieldDescription>
                {modalErrors.base_url ? <FieldError>{modalErrors.base_url}</FieldError> : null}
              </Field>

              <Field data-invalid={Boolean(modalErrors.api_key)}>
                <FieldLabel htmlFor="proxy-api-key" required={!editingProxy}>
                  模型 API Key
                </FieldLabel>
                <Input
                  id="proxy-api-key"
                  type="password"
                  autoComplete="new-password"
                  value={modalValues.api_key}
                  onChange={(event) => updateModalField('api_key', event.target.value)}
                  placeholder={editingProxy ? '留空表示保持不变' : 'sk-...'}
                />
                {modalErrors.api_key ? <FieldError>{modalErrors.api_key}</FieldError> : null}
              </Field>

              <Field data-invalid={Boolean(modalErrors.upstream_model)}>
                <FieldLabel htmlFor="proxy-model" required>
                  模型 ID
                </FieldLabel>
                <Input
                  id="proxy-model"
                  value={modalValues.upstream_model}
                  onChange={(event) => updateModalField('upstream_model', event.target.value)}
                  placeholder="如：gpt-4o"
                />
                {modalErrors.upstream_model ? <FieldError>{modalErrors.upstream_model}</FieldError> : null}
              </Field>

              <Field>
                <FieldLabel htmlFor="proxy-enabled">启用代理</FieldLabel>
                <div className="flex items-center gap-2">
                  <Switch
                    id="proxy-enabled"
                    checked={modalValues.enabled}
                    onCheckedChange={(checked) => updateModalField('enabled', Boolean(checked))}
                  />
                  <span className="text-sm text-muted-foreground">{modalValues.enabled ? '已启用' : '已停用'}</span>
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
        </DialogContent>
      </Dialog>

      {/* 接入信息弹窗 */}
      <Dialog open={Boolean(accessTarget)} onOpenChange={(open) => !open && setAccessTarget(null)}>
        <DialogContent className="sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle>接入信息</DialogTitle>
            <DialogDescription>{accessTarget?.name} 的调用方式</DialogDescription>
          </DialogHeader>
          <div className="flex min-w-0 flex-col gap-4">
            <div className="flex min-w-0 flex-col gap-1.5">
              <span className="text-sm font-medium">端点 URL</span>
              <CopyableCode value={endpointUrl} label="端点 URL" onCopy={(text) => void copyText(text)} />
            </div>
            <div className="flex min-w-0 flex-col gap-1.5">
              <span className="text-sm font-medium">model 取值</span>
              <CopyableCode
                value={accessTarget?.slug ?? ''}
                label="model 取值"
                onCopy={(text) => void copyText(text)}
              />
            </div>
            <div className="flex min-w-0 flex-col gap-1.5">
              <span className="text-sm font-medium">鉴权方式</span>
              <p className="text-sm text-muted-foreground">
                在请求头携带平台签发的 API Key：
                <code className="ml-1 rounded bg-muted px-1.5 py-0.5 font-mono text-xs break-all">
                  Authorization: Bearer &lt;你的 API Key&gt;
                </code>
              </p>
            </div>
            <div className="flex min-w-0 flex-col gap-1.5">
              <span className="text-sm font-medium">curl 示例</span>
              <div className="relative min-w-0">
                <pre className="overflow-x-auto rounded-lg border bg-muted/50 p-3 pr-10 font-mono text-xs leading-relaxed">
                  {accessCurl}
                </pre>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="absolute top-1.5 right-1.5"
                  onClick={() => void copyText(accessCurl)}
                >
                  <CopyIcon />
                  <span className="sr-only">复制 curl 示例</span>
                </Button>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setAccessTarget(null)}>
              关闭
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* 规则绑定抽屉 */}
      <Sheet open={Boolean(bindingTarget)} onOpenChange={(open) => !open && setBindingTarget(null)}>
        <SheetContent className="flex w-full flex-col gap-0 p-0 sm:max-w-md">
          <SheetHeader className="border-b">
            <SheetTitle>规则绑定</SheetTitle>
            <SheetDescription>
              {bindingTarget?.name}（model: {bindingTarget?.slug}）
            </SheetDescription>
          </SheetHeader>
          <div className="flex-1 overflow-y-auto p-4">
            <GateDiagram />
            {bindingLoading ? (
              <div className="mt-4 flex flex-col gap-2">
                {[0, 1, 2, 3].map((index) => (
                  <Skeleton key={index} className="h-11 w-full" />
                ))}
              </div>
            ) : (
              <div className="mt-4 flex flex-col gap-5">
                <section className="flex flex-col gap-2">
                  <h3 className="flex items-center gap-2 text-sm font-semibold">
                    <span className="inline-flex items-center rounded-md bg-blue-500/10 px-1.5 py-0.5 text-xs font-medium text-blue-600 dark:text-blue-400">
                      IN · 输入
                    </span>
                    审核调用方请求
                  </h3>
                  {inputRules.length > 0 ? (
                    inputRules.map((rule) => (
                      <label
                        key={rule.id}
                        className={cn(
                          'flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2.5 transition-colors',
                          selectedRuleIds.has(rule.id) ? 'border-primary/40 bg-primary/5' : 'hover:bg-muted/40',
                          !rule.enabled && 'opacity-60',
                        )}
                      >
                        <Checkbox
                          checked={selectedRuleIds.has(rule.id)}
                          onCheckedChange={() => toggleRule(rule.id)}
                        />
                        <span className="flex-1 truncate text-sm">{rule.name}</span>
                        {!rule.enabled ? <Badge variant="outline">已停用</Badge> : null}
                        <RuleTypeBadge type={rule.rule_type} />
                      </label>
                    ))
                  ) : (
                    <p className="text-xs text-muted-foreground">暂无输入规则，可在规则管理页创建</p>
                  )}
                </section>
                <section className="flex flex-col gap-2">
                  <h3 className="flex items-center gap-2 text-sm font-semibold">
                    <span className="inline-flex items-center rounded-md bg-violet-500/10 px-1.5 py-0.5 text-xs font-medium text-violet-600 dark:text-violet-400">
                      OUT · 输出
                    </span>
                    审核模型回复
                  </h3>
                  {outputRules.length > 0 ? (
                    outputRules.map((rule) => (
                      <label
                        key={rule.id}
                        className={cn(
                          'flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2.5 transition-colors',
                          selectedRuleIds.has(rule.id) ? 'border-primary/40 bg-primary/5' : 'hover:bg-muted/40',
                          !rule.enabled && 'opacity-60',
                        )}
                      >
                        <Checkbox
                          checked={selectedRuleIds.has(rule.id)}
                          onCheckedChange={() => toggleRule(rule.id)}
                        />
                        <span className="flex-1 truncate text-sm">{rule.name}</span>
                        {!rule.enabled ? <Badge variant="outline">已停用</Badge> : null}
                        <RuleTypeBadge type={rule.rule_type} />
                      </label>
                    ))
                  ) : (
                    <p className="text-xs text-muted-foreground">暂无输出规则，可在规则管理页创建</p>
                  )}
                </section>
              </div>
            )}
          </div>
          <SheetFooter className="flex-row items-center justify-between border-t">
            <span className="text-sm text-muted-foreground">已选 {selectedRuleIds.size} 条规则</span>
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => setBindingTarget(null)} disabled={bindingSaving}>
                取消
              </Button>
              <Button onClick={() => void saveBindings()} disabled={bindingLoading || bindingSaving}>
                {bindingSaving ? '保存中...' : '保存'}
              </Button>
            </div>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      {/* 删除确认 */}
      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title="删除代理"
        description={
          deleteTarget
            ? `删除后将从 ${deleteTarget.rule_count ?? 0} 条规则解绑，确定删除「${deleteTarget.name}」吗？`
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

export default Proxies
