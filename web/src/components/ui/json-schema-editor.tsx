import { useJsonSchemaEditor } from '@/lib/json-schema-editor'
import { TriangleAlert } from 'lucide-react'
import { nanoid } from 'nanoid'
import * as React from 'react'
import { FormProvider, useFieldArray } from 'react-hook-form'
import { cn } from '@/lib/utils'
import { Field, FieldList, Root } from './json-schema-form'
import { SettingsDialog } from './json-schema-settings'
import { Tooltip, TooltipContent, TooltipTrigger } from './tooltip'
export interface JsonSchemaEditorProps extends Omit<React.HTMLAttributes<HTMLDivElement>, 'onChange'> {
  rootType?: 'object' | 'array'
  defaultValue?: any
  onChange?: (schema: any) => void
  readOnly?: boolean
  /** 编辑器内部 AJV 校验错误变化时同步给宿主（用于提交门控等） */
  onErrorsChange?: (errors: unknown[] | null) => void
}

// 图形化 JSON Schema 编辑器（基于 @ht-rnd/json-schema-editor headless core 本仓移植版，见 src/lib/json-schema-editor）。
// 有意不提供 JSON 源码编辑面板（需求 1.1.1：不使用 editor 直接编写 schema）。
const JsonSchemaEditor = React.forwardRef<HTMLDivElement, JsonSchemaEditorProps>(
  ({ className, rootType = 'object', readOnly = false, onChange, defaultValue, onErrorsChange, ...props }, ref) => {
    const editor = useJsonSchemaEditor({
      rootType,
      defaultValue,
      onChange,
    })

    React.useEffect(() => {
      // 宿主应以稳定引用（useCallback）传入 onErrorsChange，此处仅响应 errors 变化
      onErrorsChange?.(editor.errors)
    }, [editor.errors])

    const { fields, append, remove } = useFieldArray({
      control: editor.form.control,
      name: 'properties',
      keyName: 'fieldId',
    })

    const handleAddField = () => {
      const id = nanoid(6)
      append({
        id,
        key: `field_${id}`,
        isRequired: false,
        schema: { type: 'string' },
      })
    }

    return (
      <FormProvider {...editor.form}>
        <div ref={ref} className={cn('w-full', className)} {...props}>
          <div className="relative flex max-h-[600px] w-full flex-col gap-3 overflow-auto rounded-lg border border-input bg-background p-4">
            {editor.errors && (
              <div className="absolute bottom-2 left-2">
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span className="cursor-default">
                      <TriangleAlert size={16} className="text-destructive" />
                    </span>
                  </TooltipTrigger>
                  <TooltipContent>{`${editor.errors.length} 处 Schema 错误`}</TooltipContent>
                </Tooltip>
              </div>
            )}
            <Root
              readOnly={readOnly}
              rootType={rootType}
              onAddField={handleAddField}
              onOpenSettings={editor.openSettings}
            />
            {rootType === 'object' && (
              <FieldList
                readOnly={readOnly}
                fields={fields as any}
                onRemove={remove}
                onOpenSettings={editor.openSettings}
              />
            )}
            {rootType === 'array' && (
              <div className="ml-2 border-l-2 border-input pl-3">
                <Field
                  readOnly={readOnly}
                  fieldPath="root.items"
                  onRemove={() => {}}
                  onOpenSettings={editor.openSettings}
                  defs={false}
                  isRootLevel={false}
                  isSchemaDirect={true}
                />
              </div>
            )}
          </div>
        </div>

        <SettingsDialog
          readOnly={readOnly}
          isOpen={editor.settingsState.isOpen}
          fieldPath={editor.settingsState.fieldPath}
          onClose={editor.closeSettings}
        />
      </FormProvider>
    )
  },
)
JsonSchemaEditor.displayName = 'JsonSchemaEditor'

export { JsonSchemaEditor }
