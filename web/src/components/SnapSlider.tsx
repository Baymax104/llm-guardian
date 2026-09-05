import * as React from 'react'
import { Slider as SliderPrimitive } from 'radix-ui'
import { animate, motion, useMotionValue, useMotionValueEvent, type AnimationPlaybackControls } from 'motion/react'
import { cn } from '@/lib/utils'

export interface SnapSliderMark {
  value: number
  label?: React.ReactNode
  description?: React.ReactNode
}

export interface SnapSliderProps {
  marks: SnapSliderMark[]

  value?: number
  defaultValue?: number

  onValueChange?: (value: number) => void
  onValueCommit?: (value: number) => void

  disabled?: boolean
  className?: string

  showLabels?: boolean
}

const SPRING = {
  type: 'spring' as const,
  stiffness: 500,
  damping: 35,
  mass: 0.7,
}

function findNearestMark(value: number, marks: SnapSliderMark[]) {
  return marks.reduce((nearest, mark) =>
    Math.abs(mark.value - value) < Math.abs(nearest.value - value) ? mark : nearest,
  )
}

function clamp(value: number, min: number, max: number) {
  return Math.min(Math.max(value, min), max)
}

function getTrackBackgroundColor(value: number, min: number, max: number) {
  const progress = clamp((value - min) / (max - min), 0, 1)
  const greenHue = 142
  const yellowHue = 48
  const redHue = 0
  const hue =
    progress <= 0.5
      ? greenHue + (yellowHue - greenHue) * (progress / 0.5)
      : yellowHue + (redHue - yellowHue) * ((progress - 0.5) / 0.5)

  return `hsl(${hue} 72% 48% / 0.28)`
}

export function SnapSlider({
  marks,
  value,
  defaultValue,
  onValueChange,
  onValueCommit,
  disabled = false,
  className,
  showLabels = true,
}: SnapSliderProps) {
  if (marks.length < 2) {
    throw new Error('SnapSlider requires at least two marks.')
  }

  const sortedMarks = React.useMemo(() => [...marks].sort((a, b) => a.value - b.value), [marks])

  const min = sortedMarks[0].value
  const max = sortedMarks[sortedMarks.length - 1].value

  const initialValue = clamp(value ?? defaultValue ?? sortedMarks[0].value, min, max)

  const motionValue = useMotionValue(initialValue)

  const [displayValue, setDisplayValue] = React.useState(initialValue)
  const [isDragging, setIsDragging] = React.useState(false)
  const [isSnapping, setIsSnapping] = React.useState(false)

  const animationRef = React.useRef<AnimationPlaybackControls | null>(null)

  useMotionValueEvent(motionValue, 'change', (latest) => {
    setDisplayValue(latest)
  })

  // 受控模式：外部 value 变化同样以 spring 动画过渡到新位置。
  // 拖动与磁吸动画期间跳过，否则旧 value 会在松手瞬间反向拉回、掐死 snap 动画。
  React.useEffect(() => {
    if (value === undefined || isDragging || isSnapping) return

    const next = clamp(value, min, max)

    if (Math.abs(next - motionValue.get()) < 0.0001) return

    animationRef.current?.stop()

    animationRef.current = animate(motionValue, next, {
      ...SPRING,
    })

    return () => {
      animationRef.current?.stop()
    }
  }, [value, min, max, isDragging, motionValue])

  const snapTo = React.useCallback(
    (target: number) => {
      const nearest = findNearestMark(target, sortedMarks)

      animationRef.current?.stop()

      setIsSnapping(true)

      animationRef.current = animate(motionValue, nearest.value, {
        ...SPRING,

        onComplete: () => {
          setIsSnapping(false)
          onValueChange?.(nearest.value)
          onValueCommit?.(nearest.value)
        },
      })
    },
    [motionValue, sortedMarks, onValueChange, onValueCommit],
  )

  const handleValueChange = ([nextValue]: number[]) => {
    animationRef.current?.stop()

    setIsDragging(true)
    setIsSnapping(false)

    // 拖动阶段即时跟随指针。
    motionValue.jump(nextValue)

    onValueChange?.(nextValue)
  }

  const handleValueCommit = ([nextValue]: number[]) => {
    setIsDragging(false)
    snapTo(nextValue)
  }

  const currentMark = findNearestMark(displayValue, sortedMarks)

  // 极细的内部步长，保证拖动阶段连续跟手。
  const internalStep = Math.max((max - min) / 1000, 0.000001)

  const getPosition = (markValue: number) => ((markValue - min) / (max - min)) * 100

  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (disabled) return

    const currentIndex = sortedMarks.findIndex((mark) => mark.value === currentMark.value)

    let nextIndex: number | undefined

    switch (event.key) {
      case 'ArrowRight':
      case 'ArrowUp':
        nextIndex = Math.min(currentIndex + 1, sortedMarks.length - 1)
        break

      case 'ArrowLeft':
      case 'ArrowDown':
        nextIndex = Math.max(currentIndex - 1, 0)
        break

      case 'Home':
        nextIndex = 0
        break

      case 'End':
        nextIndex = sortedMarks.length - 1
        break

      default:
        return
    }

    event.preventDefault()

    snapTo(sortedMarks[nextIndex].value)
  }

  return (
    <div
      className={cn('w-full select-none', disabled && 'cursor-not-allowed opacity-50', className)}
    >
      <SliderPrimitive.Root
        min={min}
        max={max}
        step={internalStep}
        value={[displayValue]}
        disabled={disabled}
        onValueChange={handleValueChange}
        onValueCommit={handleValueCommit}
        onKeyDown={handleKeyDown}
        className="relative flex h-11 w-full touch-none items-center"
      >
        {/* 轨道 */}
        <SliderPrimitive.Track
          className="relative h-9 w-full grow overflow-hidden rounded-full border border-border/50 bg-muted/70 shadow-inner"
          style={{ backgroundColor: getTrackBackgroundColor(displayValue, min, max) }}
        >
          <SliderPrimitive.Range className="absolute h-full bg-transparent" />
        </SliderPrimitive.Track>

        {/* 档位文字嵌入轨道；当前档位由拇指承载。 */}
        {showLabels &&
          sortedMarks.map((mark) => {
            const position = getPosition(mark.value)
            const selected = currentMark.value === mark.value
            const isFirst = position === 0
            const isLast = position === 100

            return (
              <button
                key={mark.value}
                type="button"
                disabled={disabled || selected}
                aria-hidden={selected}
                tabIndex={selected ? -1 : 0}
                onPointerDown={(event) => event.stopPropagation()}
                onClick={() => snapTo(mark.value)}
                className={cn(
                  'absolute top-1/2 z-10 -translate-y-1/2 whitespace-nowrap px-2 text-xs font-medium text-muted-foreground transition-colors duration-150',
                  'hover:text-foreground focus-visible:rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
                  isFirst ? 'left-2' : isLast ? 'right-2' : '-translate-x-1/2',
                  selected && 'pointer-events-none opacity-0',
                )}
                style={isFirst || isLast ? undefined : { left: `${position}%` }}
              >
                {mark.label ?? mark.value}
              </button>
            )
          })}

        {/* 滑块 */}
        <SliderPrimitive.Thumb asChild>
          <motion.span
            aria-label={
              typeof currentMark.label === 'string' ? currentMark.label : 'Slider'
            }
            animate={{
              scale: isDragging ? 1.16 : isSnapping ? 1.08 : 1,
            }}
            whileHover={{
              scale: 1.12,
            }}
            whileTap={{
              scale: 1.18,
            }}
            transition={{
              type: 'spring',
              stiffness: 500,
              damping: 30,
            }}
            className={cn(
              'relative z-20 flex size-11 items-center justify-center rounded-full border border-border/70 bg-background text-xs font-semibold text-foreground shadow-[0_2px_5px_-2px_rgba(15,23,42,0.18)] outline-none ring-1 ring-black/5',
              'focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background',
              !disabled && 'cursor-grab active:cursor-grabbing',
            )}
          >
            <span className="pointer-events-none max-w-10 truncate px-1">
              {currentMark.label ?? currentMark.value}
            </span>
          </motion.span>
        </SliderPrimitive.Thumb>
      </SliderPrimitive.Root>
    </div>
  )
}
