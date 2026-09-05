import { BotIcon, Edit3Icon, PlusIcon, Trash2Icon } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import api from '@/api'
import ProviderBadge from '@/components/ProviderBadge'
import ConfirmDialog from '@/components/ConfirmDialog'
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { CUSTOM_PROVIDER_KEY, getProvider, llmProviders } from '@/constants/llmProviders'
import { useErrorHandler } from '@/hooks/useErrorHandler'
import type { SafetyModel } from '@/types/api'

interface ModelFormValues {
  name: string
  provider: string
  base_url: string
  api_key: string
  model: string
}

type ModelFormErrors = Partial<Record<'name' | 'base_url' | 'api_key' | 'model', string>>

const createEmptyModelForm = (): ModelFormValues => ({
  name: '',
  provider: 'openai',
  base_url: getProvider('openai')?.baseUrl ?? '',
  api_key: '',
  model: '',
})

const isValidUrl = (value: string): boolean => {
  try {
    new URL(value)
    return true
  } catch {
    return false
  }
}

const validateModelForm = (values: ModelFormValues, editing: boolean): ModelFormErrors => {
  const errors: ModelFormErrors = {}

  if (!values.name.trim()) {
    errors.name = '请输入名称'
  }

  if (values.provider === CUSTOM_PROVIDER_KEY) {
    if (!values.base_url.trim()) {
      errors.base_url = '请输入 Base URL'
    } else if (!isValidUrl(values.base_url.trim())) {
      errors.base_url = 'URL 格式不正确'
    }
  }

  if (!editing && !values.api_key.trim()) {
    errors.api_key = '请输入 API Key'
  }

  if (!values.model.trim()) {
    errors.model = '请输入模型 ID'
  }

  return errors
}

const SafetyModels = () => {
  const [loading, setLoading] = useState(true)
  const [models, setModels] = useState<SafetyModel[]>([])

  const [modalVisible, setModalVisible] = useState(false)
  const [modalValues, setModalValues] = useState<ModelFormValues>(createEmptyModelForm())
  const [modalErrors, setModalErrors] = useState<ModelFormErrors>({})
  const [modalLoading, setModalLoading] = useState(false)
  const [editingModel, setEditingModel] = useState<SafetyModel | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<SafetyModel | null>(null)
  const [deleteLoading, setDeleteLoading] = useState(false)

  const { handleError, handleBusinessError, showSuccess } = useErrorHandler()

  const fetchModels = useCallback(async () => {
    setLoading(true)
    try {
      const response = await api.safetyModels.getList()
      if (response.code === 200) {
        setModels(response.data || [])
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '获取安全模型列表失败')
    } finally {
      setLoading(false)
    }
  }, [handleError, handleBusinessError])

  useEffect(() => {
    void fetchModels()
  }, [fetchModels])

  const openModal = (model: SafetyModel | null) => {
    setEditingModel(model)
    setModalErrors({})
    if (model) {
      setModalValues({
        name: model.name,
        provider: model.provider,
        base_url: model.base_url,
        api_key: '',
        model: model.model,
      })
    } else {
      setModalValues(createEmptyModelForm())
    }
    setModalVisible(true)
  }

  const closeModal = () => {
    setModalVisible(false)
    setEditingModel(null)
  }

  const updateModalField = (field: keyof ModelFormValues, value: string) => {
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
    const errors = validateModelForm(modalValues, Boolean(editingModel))
    if (Object.values(errors).some(Boolean)) {
      setModalErrors(errors)
      return
    }

    setModalLoading(true)
    try {
      const basePayload = {
        name: modalValues.name.trim(),
        provider: modalValues.provider,
        base_url: modalValues.base_url.trim(),
        model: modalValues.model.trim(),
      }
      const nextApiKey = modalValues.api_key.trim()
      const needsKey = !editingModel || nextApiKey !== ''

      const response = editingModel
        ? await api.safetyModels.update({
            ...basePayload,
            ...(needsKey ? { api_key: nextApiKey } : {}),
            id: editingModel.id,
          })
        : await api.safetyModels.create({ ...basePayload, api_key: nextApiKey })

      if (response.code === 200) {
        showSuccess(editingModel ? '已保存' : '安全模型已创建')
        closeModal()
        await fetchModels()
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '保存安全模型失败')
    } finally {
      setModalLoading(false)
    }
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    const target = deleteTarget
    setDeleteLoading(true)
    try {
      const response = await api.safetyModels.delete({ model_id: target.id })
      if (response.code === 200) {
        showSuccess('已删除')
        setDeleteTarget(null)
        await fetchModels()
      } else {
        // 被引用等业务失败：关闭确认框并 toast 后端文案
        setDeleteTarget(null)
        handleBusinessError(response)
      }
    } catch (error) {
      // 业务失败（如被引用 409）时同样关闭确认框，错误文案经 handleError toast
      setDeleteTarget(null)
      handleError(error, '删除安全模型失败')
    } finally {
      setDeleteLoading(false)
    }
  }

  const isCustomProvider = modalValues.provider === CUSTOM_PROVIDER_KEY

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">安全模型</h1>
          <p className="text-sm text-muted-foreground">配置 AI 规则使用的审核模型</p>
        </div>
        <Button onClick={() => openModal(null)}>
          <PlusIcon data-icon="inline-start" />
          新建安全模型
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>模型列表</CardTitle>
          <CardDescription>共 {models.length} 个安全模型</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {loading ? (
            <div className="flex flex-col gap-2">
              {[0, 1].map((index) => (
                <Skeleton key={index} className="h-12 w-full" />
              ))}
            </div>
          ) : models.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>名称</TableHead>
                  <TableHead>提供商</TableHead>
                  <TableHead>模型 ID</TableHead>
                  <TableHead className="w-28">被引用</TableHead>
                  <TableHead>创建时间</TableHead>
                  <TableHead className="text-right">操作</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {models.map((model) => (
                  <TableRow key={model.id}>
                    <TableCell className="font-medium">{model.name}</TableCell>
                    <TableCell>
                      <ProviderBadge provider={model.provider} />
                    </TableCell>
                    <TableCell>
                      {model.model || '-'}
                    </TableCell>
                    <TableCell>
                      <Badge variant={model.usage_count ? 'secondary' : 'outline'}>
                        {model.usage_count ?? 0} 条规则
                      </Badge>
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">{model.created_at}</TableCell>
                    <TableCell>
                      <div className="flex justify-end gap-2">
                        <Button variant="outline" size="icon-sm" onClick={() => openModal(model)}>
                          <Edit3Icon />
                          <span className="sr-only">编辑</span>
                        </Button>
                        <Button variant="destructive" size="icon-sm" onClick={() => setDeleteTarget(model)}>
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
                  <BotIcon />
                </EmptyMedia>
                <EmptyTitle>还没有安全模型</EmptyTitle>
                <EmptyDescription>创建一个审核模型，为 AI 规则提供判定能力</EmptyDescription>
              </EmptyHeader>
              <EmptyContent>
                <Button onClick={() => openModal(null)}>
                  <PlusIcon data-icon="inline-start" />
                  新建安全模型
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
            <DialogTitle>{editingModel ? '编辑安全模型' : '新建安全模型'}</DialogTitle>
            <DialogDescription>
              {editingModel ? '修改审核模型配置，API Key 留空表示保持不变' : '配置一个 OpenAI 兼容的审核模型'}
            </DialogDescription>
          </DialogHeader>
          <form className="grid min-h-0 flex-1 grid-rows-[minmax(0,1fr)_auto] gap-4" onSubmit={handleSubmit}>
            <DialogBody>
            <FieldGroup>
              <Field data-invalid={Boolean(modalErrors.name)}>
                <FieldLabel htmlFor="model-name" required>
                  名称
                </FieldLabel>
                <Input
                  id="model-name"
                  value={modalValues.name}
                  onChange={(event) => updateModalField('name', event.target.value)}
                  placeholder="如：审核专用模型"
                />
                {modalErrors.name ? <FieldError>{modalErrors.name}</FieldError> : null}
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
                <FieldLabel htmlFor="model-base-url" required>
                  Base URL
                </FieldLabel>
                <Input
                  id="model-base-url"
                  value={modalValues.base_url}
                  readOnly={!isCustomProvider}
                  onChange={(event) => updateModalField('base_url', event.target.value)}
                  placeholder="https://..."
                />
                <FieldDescription>
                  {isCustomProvider ? '自定义提供商需输入完整的 OpenAI 兼容地址' : '由所选提供商自动填充'}
                </FieldDescription>
                {modalErrors.base_url ? <FieldError>{modalErrors.base_url}</FieldError> : null}
              </Field>

              <Field data-invalid={Boolean(modalErrors.api_key)}>
                <FieldLabel htmlFor="model-api-key" required={!editingModel}>
                  API Key
                </FieldLabel>
                <Input
                  id="model-api-key"
                  type="password"
                  autoComplete="new-password"
                  value={modalValues.api_key}
                  onChange={(event) => updateModalField('api_key', event.target.value)}
                  placeholder={editingModel ? '留空表示保持不变' : 'sk-...'}
                />
                {modalErrors.api_key ? <FieldError>{modalErrors.api_key}</FieldError> : null}
              </Field>

              <Field data-invalid={Boolean(modalErrors.model)}>
                <FieldLabel htmlFor="model-id" required>
                  模型 ID
                </FieldLabel>
                <Input
                  id="model-id"
                  value={modalValues.model}
                  onChange={(event) => updateModalField('model', event.target.value)}
                  placeholder="如：gpt-4o-mini"
                />
                {modalErrors.model ? <FieldError>{modalErrors.model}</FieldError> : null}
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

      {/* 删除确认 */}
      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title="删除安全模型"
        description={
          deleteTarget?.usage_count
            ? `「${deleteTarget.name}」正被 ${deleteTarget.usage_count} 条 AI 规则使用，删除前需先解除引用。`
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

export default SafetyModels
