import { CopyIcon, KeyRoundIcon, PlusIcon, ShieldAlertIcon, Trash2Icon } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import api from '@/api'
import ConfirmDialog from '@/components/ConfirmDialog'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Field, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { useErrorHandler } from '@/hooks/useErrorHandler'
import type { ApiKeyCreated, ApiKeyItem } from '@/types/api'

interface KeyFormValues {
  name: string
}

type KeyFormErrors = Partial<Record<'name', string>>

const validateKeyForm = (values: KeyFormValues): KeyFormErrors => {
  const errors: KeyFormErrors = {}
  if (!values.name.trim()) {
    errors.name = '请输入名称'
  } else if (values.name.trim().length > 64) {
    errors.name = '名称不能超过 64 个字符'
  }
  return errors
}

const ApiKeys = () => {
  const [loading, setLoading] = useState(true)
  const [apiKeys, setApiKeys] = useState<ApiKeyItem[]>([])

  const [createVisible, setCreateVisible] = useState(false)
  const [createValues, setCreateValues] = useState<KeyFormValues>({ name: '' })
  const [createErrors, setCreateErrors] = useState<KeyFormErrors>({})
  const [createLoading, setCreateLoading] = useState(false)

  const [createdKey, setCreatedKey] = useState<ApiKeyCreated | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<ApiKeyItem | null>(null)
  const [deleteLoading, setDeleteLoading] = useState(false)

  const { handleError, handleBusinessError, showSuccess } = useErrorHandler()

  const fetchApiKeys = useCallback(async () => {
    setLoading(true)
    try {
      const response = await api.apiKeys.getList()
      if (response.code === 200) {
        setApiKeys(response.data || [])
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '获取 API Key 列表失败')
    } finally {
      setLoading(false)
    }
  }, [handleError, handleBusinessError])

  useEffect(() => {
    void fetchApiKeys()
  }, [fetchApiKeys])

  const copyText = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text)
      showSuccess('已复制')
    } catch (error) {
      handleError(error, '复制失败，请手动复制')
    }
  }

  const openCreate = () => {
    setCreateValues({ name: '' })
    setCreateErrors({})
    setCreateVisible(true)
  }

  const handleCreate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const errors = validateKeyForm(createValues)
    if (errors.name) {
      setCreateErrors(errors)
      return
    }

    setCreateLoading(true)
    try {
      const response = await api.apiKeys.create({ name: createValues.name.trim() })
      if (response.code === 200 && response.data) {
        setCreateVisible(false)
        setCreatedKey(response.data)
        await fetchApiKeys()
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '创建 API Key 失败')
    } finally {
      setCreateLoading(false)
    }
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    const target = deleteTarget
    setDeleteLoading(true)
    try {
      const response = await api.apiKeys.delete({ key_id: target.id })
      if (response.code === 200) {
        showSuccess('已删除')
        setDeleteTarget(null)
        await fetchApiKeys()
      } else {
        handleBusinessError(response)
      }
    } catch (error) {
      handleError(error, '删除 API Key 失败')
    } finally {
      setDeleteLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">API Key</h1>
          <p className="text-sm text-muted-foreground">管理调用代理端点的访问密钥</p>
        </div>
        <Button onClick={openCreate}>
          <PlusIcon data-icon="inline-start" />
          新建 API Key
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>密钥列表</CardTitle>
          <CardDescription>共 {apiKeys.length} 个密钥</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {loading ? (
            <div className="flex flex-col gap-2">
              {[0, 1].map((index) => (
                <Skeleton key={index} className="h-12 w-full" />
              ))}
            </div>
          ) : apiKeys.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>名称</TableHead>
                  <TableHead>Key</TableHead>
                  <TableHead>创建时间</TableHead>
                  <TableHead className="text-right">操作</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {apiKeys.map((apiKey) => (
                  <TableRow key={apiKey.id}>
                    <TableCell className="font-medium">{apiKey.name}</TableCell>
                    <TableCell>
                      <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">{apiKey.masked_key}</code>
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">{apiKey.created_at}</TableCell>
                    <TableCell>
                      <div className="flex justify-end">
                        <Button variant="destructive" size="icon-sm" onClick={() => setDeleteTarget(apiKey)}>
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
                  <KeyRoundIcon />
                </EmptyMedia>
                <EmptyTitle>还没有 API Key</EmptyTitle>
                <EmptyDescription>创建一个密钥，让调用方通过守门链路访问代理</EmptyDescription>
              </EmptyHeader>
              <EmptyContent>
                <Button onClick={openCreate}>
                  <PlusIcon data-icon="inline-start" />
                  新建 API Key
                </Button>
              </EmptyContent>
            </Empty>
          )}
        </CardContent>
      </Card>

      {/* 新建弹窗（仅名称） */}
      <Dialog open={createVisible} onOpenChange={setCreateVisible}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>新建 API Key</DialogTitle>
            <DialogDescription>创建后仅在下一步展示一次完整密钥</DialogDescription>
          </DialogHeader>
          <form className="flex flex-col gap-4" onSubmit={handleCreate}>
            <FieldGroup>
              <Field data-invalid={Boolean(createErrors.name)}>
                <FieldLabel htmlFor="api-key-name" required>
                  名称
                </FieldLabel>
                <Input
                  id="api-key-name"
                  value={createValues.name}
                  onChange={(event) => {
                    setCreateValues((current) => ({ ...current, name: event.target.value }))
                    setCreateErrors((current) => ({ ...current, name: undefined }))
                  }}
                  placeholder="如：生产环境"
                />
                {createErrors.name ? <FieldError>{createErrors.name}</FieldError> : null}
              </Field>
            </FieldGroup>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setCreateVisible(false)} disabled={createLoading}>
                取消
              </Button>
              <Button type="submit" disabled={createLoading}>
                {createLoading ? '创建中...' : '创建'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* 一次性展示态 */}
      <Dialog open={Boolean(createdKey)} onOpenChange={(open) => !open && setCreatedKey(null)}>
        <DialogContent className="sm:max-w-md" onPointerDownOutside={(event) => event.preventDefault()}>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <ShieldAlertIcon className="size-5 text-amber-500" />
              API Key 已创建
            </DialogTitle>
            <DialogDescription>
              「{createdKey?.name}」创建成功。完整密钥仅此一次展示，关闭后无法再次查看。
            </DialogDescription>
          </DialogHeader>
          <div className="flex flex-col gap-3">
            <div className="flex items-center gap-2 rounded-lg border bg-muted/40 p-3">
              <code className="flex-1 break-all font-mono text-xs leading-relaxed">{createdKey?.key}</code>
              <Button
                variant="ghost"
                size="icon-sm"
                className="shrink-0"
                onClick={() => createdKey && void copyText(createdKey.key)}
              >
                <CopyIcon />
                <span className="sr-only">复制完整密钥</span>
              </Button>
            </div>
            <p className="text-xs text-muted-foreground">
              请立即复制并妥善保存。调用代理端点时以
              <code className="mx-1 rounded bg-muted px-1 py-0.5 font-mono">Authorization: Bearer &lt;密钥&gt;</code>
              方式携带。
            </p>
          </div>
          <DialogFooter>
            <Button onClick={() => setCreatedKey(null)}>我已保存，关闭</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* 删除确认 */}
      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title="删除 API Key"
        description={deleteTarget ? `确定删除「${deleteTarget.name}」吗？使用该密钥的调用将立即失效。` : ''}
        confirmText="删除"
        destructive
        loading={deleteLoading}
        onConfirm={() => void handleDelete()}
      />
    </div>
  )
}

export default ApiKeys
