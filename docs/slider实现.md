先安装：

pnpm add @radix-ui/react-slider motion
snap-slider.tsx
"use client"

import * as React from "react"
import * as SliderPrimitive from "@radix-ui/react-slider"
import {
  animate,
  motion,
  useMotionValue,
  useMotionValueEvent,
  type AnimationPlaybackControls,
} from "motion/react"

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
  type: "spring" as const,
  stiffness: 500,
  damping: 35,
  mass: 0.7,
}

function findNearestMark(value: number, marks: SnapSliderMark[]) {
  return marks.reduce((nearest, mark) =>
    Math.abs(mark.value - value) < Math.abs(nearest.value - value)
      ? mark
      : nearest,
  )
}

function clamp(value: number, min: number, max: number) {
  return Math.min(Math.max(value, min), max)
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
    throw new Error("SnapSlider requires at least two marks.")
  }

  const sortedMarks = React.useMemo(
    () => [...marks].sort((a, b) => a.value - b.value),
    [marks],
  )

  const min = sortedMarks[0].value
  const max = sortedMarks[sortedMarks.length - 1].value

  const initialValue = clamp(
    value ?? defaultValue ?? sortedMarks[0].value,
    min,
    max,
  )

  const motionValue = useMotionValue(initialValue)

  const [displayValue, setDisplayValue] = React.useState(initialValue)
  const [isDragging, setIsDragging] = React.useState(false)
  const [isSnapping, setIsSnapping] = React.useState(false)

  const animationRef =
    React.useRef<AnimationPlaybackControls | null>(null)

  useMotionValueEvent(motionValue, "change", latest => {
    setDisplayValue(latest)
  })

  // Controlled mode:
  // external value changes also animate to the new position.
  React.useEffect(() => {
    if (value === undefined || isDragging) return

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

    // During dragging, follow the pointer immediately.
    motionValue.jump(nextValue)

    onValueChange?.(nextValue)
  }

  const handleValueCommit = ([nextValue]: number[]) => {
    setIsDragging(false)
    snapTo(nextValue)
  }

  const currentMark = findNearestMark(displayValue, sortedMarks)

  // Fine-grained internal step keeps pointer dragging continuous.
  const internalStep = Math.max((max - min) / 1000, 0.000001)

  const getPosition = (markValue: number) =>
    ((markValue - min) / (max - min)) * 100

  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (disabled) return

    const currentIndex = sortedMarks.findIndex(
      mark => mark.value === currentMark.value,
    )

    let nextIndex: number | undefined

    switch (event.key) {
      case "ArrowRight":
      case "ArrowUp":
        nextIndex = Math.min(currentIndex + 1, sortedMarks.length - 1)
        break

      case "ArrowLeft":
      case "ArrowDown":
        nextIndex = Math.max(currentIndex - 1, 0)
        break

      case "Home":
        nextIndex = 0
        break

      case "End":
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
      className={[
        "w-full select-none",
        disabled ? "cursor-not-allowed opacity-50" : "",
        className ?? "",
      ].join(" ")}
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
        className="relative flex h-8 w-full touch-none items-center"
      >
        {/* Track */}
        <SliderPrimitive.Track className="relative h-1.5 w-full grow overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
          <SliderPrimitive.Range className="absolute h-full bg-zinc-900 dark:bg-zinc-100" />
        </SliderPrimitive.Track>

        {/* Marks */}
        {sortedMarks.map(mark => {
          const position = getPosition(mark.value)
          const active = displayValue >= mark.value

          return (
            <span
              key={mark.value}
              aria-hidden
              className={[
                "pointer-events-none absolute top-1/2 size-2.5",
                "-translate-x-1/2 -translate-y-1/2 rounded-full",
                "border-2 transition-colors duration-150",
                active
                  ? "border-zinc-900 bg-zinc-900 dark:border-zinc-100 dark:bg-zinc-100"
                  : "border-zinc-300 bg-white dark:border-zinc-700 dark:bg-zinc-950",
              ].join(" ")}
              style={{
                left: `${position}%`,
              }}
            />
          )
        })}

        {/* Thumb */}
        <SliderPrimitive.Thumb asChild>
          <motion.span
            aria-label={
              typeof currentMark.label === "string"
                ? currentMark.label
                : "Slider"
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
              type: "spring",
              stiffness: 500,
              damping: 30,
            }}
            className={[
              "relative z-10 block size-5 rounded-full",
              "border-2 border-zinc-900 bg-white",
              "shadow-sm outline-none",
              "ring-offset-background",
              "transition-shadow",
              "focus-visible:ring-2",
              "focus-visible:ring-zinc-400",
              "focus-visible:ring-offset-2",
              "dark:border-zinc-100 dark:bg-zinc-950",
              disabled ? "" : "cursor-grab active:cursor-grabbing",
            ].join(" ")}
          />
        </SliderPrimitive.Thumb>
      </SliderPrimitive.Root>

      {/* Labels */}
      {showLabels && (
        <div className="relative mt-2 h-10">
          {sortedMarks.map(mark => {
            const position = getPosition(mark.value)
            const selected = currentMark.value === mark.value

            return (
              <button
                key={mark.value}
                type="button"
                disabled={disabled}
                onClick={() => snapTo(mark.value)}
                className={[
                  "absolute -translate-x-1/2 whitespace-nowrap",
                  "text-xs transition-all duration-150",
                  selected
                    ? "font-medium text-zinc-950 dark:text-zinc-50"
                    : "text-zinc-500 hover:text-zinc-800 dark:text-zinc-500 dark:hover:text-zinc-300",
                ].join(" ")}
                style={{
                  left: `${position}%`,
                }}
              >
                {mark.label ?? mark.value}
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}
使用
"use client"

import * as React from "react"
import { SnapSlider } from "@/components/snap-slider"

const marks = [
  { value: 0, label: "关闭" },
  { value: 20, label: "保守" },
  { value: 50, label: "平衡" },
  { value: 75, label: "激进" },
  { value: 100, label: "最大" },
]

export function Example() {
  const [value, setValue] = React.useState(50)

  return (
    <div className="w-[480px] space-y-5">
      <div>
        <div className="text-sm font-medium">
          响应强度
        </div>

        <div className="mt-1 text-sm text-zinc-500">
          当前：{value}
        </div>
      </div>

      <SnapSlider
        marks={marks}
        value={value}
        onValueCommit={setValue}
      />
    </div>
  )
}

它的实际状态变化是：

拖动

●━━━━━━━━━●━━━━━━━━━◉━━━━━━━━━○━━━━━━━━━○
0         20        47        75        100
                    ↑
                  跟随鼠标


松手

47 ───────── spring ─────────→ 50


完成

●━━━━━━━━━●━━━━━━━━━●━━━━━━━━━○━━━━━━━━━○
0         20        50        75        100
                    ↑
                   平衡

这里我特意没有给 Radix 设置 step={25} 之类的离散 step。否则 Slider 在拖动阶段就会直接量化成一档一档跳，达不到“先自由拖动，再磁吸”的感觉。Radix 的 step 本身控制的是数值步长，所以组件内部用了一个很细的 step，让拖动看起来连续。

Spring 参数目前是：

{
  stiffness: 500,
  damping: 35,
  mass: 0.7,
}

Motion 的 stiffness、damping 和 mass 正是物理 Spring 的主要参数。

我会建议保留这种偏硬、低回弹的配置。对于设置面板/AI 产品 UI，磁吸应该是：

───────●
       └──→ ●
          很快吸过去

而不是：

───────●
       └────→ ● → ← → ←
              明显弹来弹去

后者更像 showcase 动画，不太像生产级控件。

另外，这个实现支持不等距档位，比如：

const marks = [
  { value: 0, label: "关闭" },
  { value: 10, label: "低" },
  { value: 30, label: "标准" },
  { value: 70, label: "高" },
  { value: 100, label: "极高" },
]

吸附是按照实际数值距离寻找最近 mark，而不是简单按数组索引计算，因此这种情况也能正确工作。

Motion 当前推荐从 motion/react 导入 React API，并原生支持 physics-based spring；Radix Slider 当前也继续提供 controlled value、onValueChange 和 onValueCommit，这套组合适合实现这种交互。