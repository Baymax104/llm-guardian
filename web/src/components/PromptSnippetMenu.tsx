import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

import type { SafetySnippet } from '@/constants/safetySnippets'
import { cn } from '@/lib/utils'

/**
 * 提示词片段斜杠命令弹窗：包装受控 textarea，输入 `/`（行首或空白后）在光标处
 * 弹出内置片段列表，选中后将触发符号与过滤词替换为片段完整文本。
 *
 * 定位方案：textarea 同容器内叠一个隐藏 mirror（复制排版样式），渲染光标前文本 +
 * marker span；marker 视口坐标在 layout effect 中直接写入 fixed 浮层的 style，
 * 因此弹窗可随光标移动持续跟随（Radix Popover 仅在 open/resize/scroll 时重定位，不适用）。
 */

/**
 * mirror 排版样式——须与接入方 Textarea 实际渲染的排版 class 保持一致
 * （当前 SafetyRules：min-h-40 text-sm leading-relaxed + Textarea 基础样式 px-2.5 py-2 / 1px border）。
 * 不一致会导致弹窗相对光标偏移。
 */
const MIRROR_LAYOUT_CLASS =
  'min-h-40 px-2.5 py-2 text-sm leading-relaxed box-border whitespace-pre-wrap break-words border border-transparent'

const MENU_WIDTH = 288
const VIEWPORT_MARGIN = 8
const CARET_OFFSET = 4
/** 首帧定位时浮层高度兜底估算（浮层已挂载时优先读真实 offsetHeight；实测两选项 + hint ≈ 145） */
const MENU_HEIGHT_FALLBACK = 160

/** 检测光标前最近的斜杠触发：`/` 须位于行首或空白后，且 `/` 到光标间无空白。 */
const detectSlashQuery = (
  value: string,
  caret: number,
): { startIndex: number; query: string } | null => {
  for (let i = caret - 1; i >= 0; i -= 1) {
    const ch = value[i]!
    if (/\s/.test(ch)) return null
    if (ch === '/') {
      const prev = i > 0 ? value[i - 1] : undefined
      if (prev === undefined || /\s/.test(prev)) {
        return { startIndex: i, query: value.slice(i + 1, caret) }
      }
      return null
    }
  }
  return null
}

interface SlashMenuState {
  /** 触发 `/` 在 value 中的下标 */
  startIndex: number
  /** 触发时光标下标（替换终点） */
  caretIndex: number
}

export interface PromptSnippetTextareaProps {
  ref: React.RefObject<HTMLTextAreaElement | null>
  value: string
  role: 'combobox'
  'aria-expanded': boolean
  'aria-controls': string
  'aria-autocomplete': 'list'
  'aria-activedescendant': string | undefined
  onChange: React.ChangeEventHandler<HTMLTextAreaElement>
  onKeyDown: React.KeyboardEventHandler<HTMLTextAreaElement>
  onSelect: React.ReactEventHandler<HTMLTextAreaElement>
  onBlur: React.FocusEventHandler<HTMLTextAreaElement>
  onCompositionStart: React.CompositionEventHandler<HTMLTextAreaElement>
  onCompositionEnd: React.CompositionEventHandler<HTMLTextAreaElement>
}

interface PromptSnippetMenuProps {
  snippets: SafetySnippet[]
  value: string
  onChange: (value: string) => void
  /** 渲染被包装的 textarea；spread 返回的 props 并附加自身 id/className/placeholder 等 */
  children: (textarea: PromptSnippetTextareaProps) => ReactNode
}

const PromptSnippetMenu = ({ snippets, value, onChange, children }: PromptSnippetMenuProps) => {
  const listId = useId()
  const textareaRef = useRef<HTMLTextAreaElement | null>(null)
  const markerRef = useRef<HTMLSpanElement | null>(null)
  const layerRef = useRef<HTMLDivElement | null>(null)
  const [menu, setMenu] = useState<SlashMenuState | null>(null)
  const [activeIndex, setActiveIndex] = useState(0)
  const [isComposing, setIsComposing] = useState(false)
  // 首帧坐标：null 时浮层 hidden 且偏移屏外；layout effect 计算好坐标后一次性写入，
  // left/top 与 visibility 在同一次 render 中原子生效，避免「先以初始坐标 paint 再
  // 被命令式修正」造成的首帧闪烁（CPU 繁忙时该窗口会被放大）。
  const [layerPos, setLayerPos] = useState<{ left: number; top: number } | null>(null)
  // Escape 关闭菜单后抑制紧随的一次 onSelect 聚合派发（selection 未变的伪事件）
  const suppressNextSelectRef = useRef(false)
  // 以 ref 镜像 menu 状态，供事件监听/回调读取最新值（见下方 Escape 拦截说明）
  const menuRef = useRef(menu)

  const filtered = menu
    ? snippets.filter((snippet) => {
        const query = value.slice(menu.startIndex + 1, menu.caretIndex).toLowerCase()
        return snippet.label.toLowerCase().includes(query) || snippet.key.toLowerCase().includes(query)
      })
    : []
  const activeItem = filtered[activeIndex]

  const syncMenuFromCaret = useCallback(
    (currentValue: string, caret: number, composing: boolean) => {
      if (composing) return
      const detected = detectSlashQuery(currentValue, caret)
      setMenu((current) => {
        if (!detected) return null
        if (current && current.startIndex === detected.startIndex && current.caretIndex === caret) return current
        return { startIndex: detected.startIndex, caretIndex: caret }
      })
      if (detected) {
        setActiveIndex(0)
        // 新开菜单时清空上次残留的首帧坐标，浮层重新走「hidden 挂载 → 定位 → 显示」流程
        if (menuRef.current === null) setLayerPos(null)
      }
    },
    [],
  )

  // 浮层定位：读取 marker 视口坐标，按菜单高度计算目标坐标（含翻转与视口钳制）。
  const computeLayerPosition = useCallback((menuHeight: number): { left: number; top: number } | null => {
    const marker = markerRef.current
    if (!marker) return null
    const bounds = marker.getBoundingClientRect()
    const flip =
      bounds.bottom + menuHeight + CARET_OFFSET > window.innerHeight - VIEWPORT_MARGIN &&
      bounds.top - menuHeight - CARET_OFFSET >= VIEWPORT_MARGIN
    const left = Math.min(
      Math.max(bounds.left, VIEWPORT_MARGIN),
      Math.max(window.innerWidth - MENU_WIDTH - VIEWPORT_MARGIN, VIEWPORT_MARGIN),
    )
    return { left, top: flip ? bounds.top - menuHeight - CARET_OFFSET : bounds.bottom + CARET_OFFSET }
  }, [])

  // 命令式定位：负责首帧之后的持续跟随（光标移动、scroll/resize），React 不重写
  // 未变化的 style prop，命令式写入的坐标得以保留。
  // 同时订阅 scroll/resize（capture 覆盖 Dialog 内嵌滚动容器），保证弹窗持续贴合光标。
  const positionLayer = useCallback(() => {
    const layer = layerRef.current
    if (!layer) return
    const next = computeLayerPosition(layer.offsetHeight)
    if (!next) return
    layer.style.left = `${next.left}px`
    layer.style.top = `${next.top.toFixed(1)}px`
  }, [computeLayerPosition])

  useLayoutEffect(() => {
    if (menu === null) return
    if (layerPos === null) {
      // 首帧：计算坐标写入 state，hidden → 定位后 visible 由同一次 render 原子切换。
      // 这是 React 官方认可的「paint 前测量 DOM 并调整」escape hatch（layout effect 内
      // setState 在浏览器 paint 前 flush），非级联渲染反模式，故对 lint 规则禁用。
      const layer = layerRef.current
      const next = computeLayerPosition(layer?.offsetHeight ?? MENU_HEIGHT_FALLBACK)
      // eslint-disable-next-line react-hooks/set-state-in-effect
      if (next) setLayerPos(next)
    } else {
      positionLayer()
    }
    const onViewportChange = () => positionLayer()
    window.addEventListener('resize', onViewportChange)
    window.addEventListener('scroll', onViewportChange, true)
    return () => {
      window.removeEventListener('resize', onViewportChange)
      window.removeEventListener('scroll', onViewportChange, true)
    }
  }, [menu, value, filtered.length, positionLayer, layerPos, computeLayerPosition])

  // Escape 拦截：Radix Dialog 的 Escape 监听挂在 document 捕获阶段，先于 textarea
  // 的事件处理执行，目标层 stopPropagation 无法阻止。组件挂载期间常驻 window 捕获
  // 监听（早于 document），菜单打开时拦截 Escape 仅关闭弹窗，不关闭宿主 Dialog。
  // 通过 ref 读取菜单状态，避免 [menu] 依赖带来的挂载时序窗口。
  // 注意：Escape 关闭后，React 会在 keyup 后聚合派发一次 onSelect（selection 实际
  // 未变），若放行会因 value/caret 未变而立即重开菜单，故设置一次性抑制标志。
  useEffect(() => {
    menuRef.current = menu
  }, [menu])
  useEffect(() => {
    const onWindowKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return
      if (menuRef.current === null) return
      event.preventDefault()
      event.stopPropagation()
      suppressNextSelectRef.current = true
      setMenu(null)
    }
    window.addEventListener('keydown', onWindowKeyDown, true)
    return () => window.removeEventListener('keydown', onWindowKeyDown, true)
  }, [setMenu])

  const handleTextareaChange: React.ChangeEventHandler<HTMLTextAreaElement> = (event) => {
    const next = event.target.value
    onChange(next)
    syncMenuFromCaret(next, event.target.selectionStart ?? next.length, isComposing || event.nativeEvent.isComposing)
  }

  const handleTextareaSelect: React.ReactEventHandler<HTMLTextAreaElement> = (event) => {
    if (suppressNextSelectRef.current) {
      suppressNextSelectRef.current = false
      return
    }
    const target = event.target as HTMLTextAreaElement
    syncMenuFromCaret(target.value, target.selectionStart ?? target.value.length, isComposing)
  }

  const handleTextareaBlur = () => setMenu(null)

  const handleCompositionEnd: React.CompositionEventHandler<HTMLTextAreaElement> = (event) => {
    setIsComposing(false)
    const target = event.target as HTMLTextAreaElement
    syncMenuFromCaret(target.value, target.selectionStart ?? target.value.length, false)
  }

  const selectSnippet = (snippet: SafetySnippet) => {
    if (!menu) return
    const { startIndex, caretIndex } = menu
    const next = value.slice(0, startIndex) + snippet.content + value.slice(caretIndex)
    setMenu(null)
    onChange(next)
    requestAnimationFrame(() => {
      const textarea = textareaRef.current
      const pos = startIndex + snippet.content.length
      textarea?.focus()
      textarea?.setSelectionRange(pos, pos)
    })
  }

  const handleTextareaKeyDown: React.KeyboardEventHandler<HTMLTextAreaElement> = (event) => {
    if (menu === null || event.nativeEvent.isComposing) return
    const count = Math.max(filtered.length, 1)
    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault()
        setActiveIndex((current) => (current + 1) % count)
        break
      case 'ArrowUp':
        event.preventDefault()
        setActiveIndex((current) => (current - 1 + count) % count)
        break
      case 'Enter':
      case 'Tab':
        if (activeItem) {
          event.preventDefault()
          selectSnippet(activeItem)
        }
        break
      case 'Escape':
        // 仅关闭弹窗，不冒泡关闭宿主 Dialog（主拦截在 window 捕获监听，见上）
        event.preventDefault()
        event.stopPropagation()
        suppressNextSelectRef.current = true
        setMenu(null)
        break
      default:
        break
    }
  }

  const textareaProps: PromptSnippetTextareaProps = {
    ref: textareaRef,
    value,
    role: 'combobox',
    'aria-expanded': menu !== null,
    'aria-controls': listId,
    'aria-autocomplete': 'list',
    'aria-activedescendant': menu && activeItem ? `${listId}-option-${activeItem.key}` : undefined,
    onChange: handleTextareaChange,
    onKeyDown: handleTextareaKeyDown,
    onSelect: handleTextareaSelect,
    onBlur: handleTextareaBlur,
    onCompositionStart: () => setIsComposing(true),
    onCompositionEnd: handleCompositionEnd,
  }

  return (
    <div className="relative">
      {children(textareaProps)}
      {menu !== null ? (
        <div
          aria-hidden="true"
          className={cn(
            'pointer-events-none invisible absolute inset-0 z-0',
            MIRROR_LAYOUT_CLASS,
          )}
        >
          {value.slice(0, menu.caretIndex)}
          <span ref={markerRef} className="inline-block h-0 w-0 align-baseline" />
        </div>
      ) : null}
      {menu !== null
        ? createPortal(
            <div
              ref={layerRef}
              id={listId}
              role="listbox"
              onMouseDown={(event) => event.preventDefault()}
              // transition-none 必须保留：duration-75 同时设置 transition-duration，
              // 而 transition-property 的 CSS 初始值是 all——若不显式禁用，挂载时
              // left 从 -9999 → 目标坐标与 visibility 的变化会被串成 75ms 过渡动画，
              // 表现为浮层从屏幕左侧滑入光标位置；后续光标跟随也会有 75ms 粘滞。
              className="pointer-events-auto fixed z-[60] w-72 animate-in fade-in-0 zoom-in-95 rounded-lg bg-popover p-1.5 text-popover-foreground shadow-md ring-1 ring-foreground/10 transition-none duration-75"
              style={{
                left: layerPos?.left ?? -9999,
                top: layerPos?.top ?? 0,
                visibility: layerPos ? 'visible' : 'hidden',
              }}
            >
              {filtered.length === 0 ? (
                <div className="px-2.5 py-3 text-center text-xs text-muted-foreground">无匹配片段</div>
              ) : (
                filtered.map((snippet, index) => (
                  <button
                    key={snippet.key}
                    type="button"
                    role="option"
                    id={`${listId}-option-${snippet.key}`}
                    aria-selected={index === activeIndex}
                    className={cn(
                      'flex w-full flex-col items-start gap-0.5 rounded-md px-2.5 py-2 text-left outline-hidden transition-colors',
                      index === activeIndex && 'bg-accent',
                    )}
                    onMouseEnter={() => setActiveIndex(index)}
                    onClick={() => selectSnippet(snippet)}
                  >
                    <span className="text-sm font-medium">{snippet.label}</span>
                    <span className="max-w-full truncate text-xs text-muted-foreground">
                      {snippet.content}
                    </span>
                  </button>
                ))
              )}
              <div className="flex items-center justify-between px-2.5 pb-0.5 pt-1.5 text-[11px] text-muted-foreground">
                <span>内置片段</span>
                <span>↑↓ 选择 · Enter 插入 · Esc 关闭</span>
              </div>
            </div>,
            document.body,
          )
        : null}
    </div>
  )
}

export default PromptSnippetMenu
