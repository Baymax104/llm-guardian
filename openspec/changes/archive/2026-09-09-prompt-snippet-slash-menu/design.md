## Context

`web/src/pages/SafetyRules/index.tsx` 的 AI 规则表单中，「规则提示词」textarea 目前通过 FieldLabel 右侧「插入片段」DropdownMenu 选择片段，调用 `insertSnippet()` 在光标处展开插入。片段数据来自 `web/src/constants/safetySnippets.ts`（`{key, label, content}[]`，1.0 两项，后续可能后端化）。

目标交互改为 textarea 内输入 `/` 触发的光标锚定弹窗（slash-command）。约束：

- 无 cmdk / @floating-ui 直接依赖；可用 `radix-ui@1.4.3` 聚合包的 Popover（`web/src/components/ui/popover.tsx`，含 `PopoverAnchor`）
- 宿主是 Radix modal Dialog（z-50 + 焦点陷阱），嵌套浮层须保持 textarea 焦点
- textarea 样式：`min-h-40 text-sm leading-relaxed`，可换行、可多行

## Goals / Non-Goals

**Goals:**

- 输入 `/`（行首或前导空白后）在光标像素位置弹出片段列表，写作心流内完成插入
- 支持过滤（`/` 后文本对 label/key 不区分大小写子串匹配）、键盘导航（↑↓/Enter/Esc）、鼠标点击
- 选中后 `/` + 查询文本替换为片段完整内容，光标落在文本末尾（维持「展开为完整文本，非占位标签」语义）
- 复用现有 `safetySnippets` 数据与受控表单状态（`modalValues.prompt`），零新增依赖
- 弹窗组件可复用（未来其他长文本输入场景）

**Non-Goals:**

- 片段后端化 / 动态片段来源（1.0 仍为前端常量）
- 片段预览、多级片段、自定义片段管理
- 多触发符号（`@`、`#` 等）——仅 `/`
- 其他 textarea（词表导入等）接入

## Decisions

### D1. 光标定位：textarea mirror 方案（非 floating-ui virtual element）

在 textarea 同位置叠一个隐藏 mirror `<div>`（`position:absolute; visibility:hidden`），复制 textarea 的关键排版样式（font、padding、border-width、width、line-height、white-space:pre-wrap、word-wrap），内部渲染「光标前文本 + marker `<span>`」。marker 的 `offsetLeft/offsetTop` 即光标像素坐标，`PopoverAnchor asChild` 包住 marker。

- 备选 1：`@floating-ui/dom` virtual element + `computePosition`——radix-ui 是聚合包，`@floating-ui/react-dom` 属传递依赖，直接 import 是幽灵依赖，需显式 `pnpm add`；为 60 行的定位逻辑引依赖不值。
- 备选 2：弹窗锚定整个 textarea——实现最简，但光标在首行时弹窗悬空在输入框下缘，体验明显劣化。
- mirror 方案是 textarea caret 弹窗的经典做法，零依赖、精度足够（无需处理滚动视口外自动滚动这类边缘场景，textarea 本体不滚动——`min-h-40` 高度自适应内容）。

### D2. 弹层载体：自绘 fixed 定位 portal 浮层（非 Radix Popover）

`createPortal` 渲染到 `document.body`（z-[60]，高于 Dialog z-50），`position: fixed` + marker `getBoundingClientRect()` 视口坐标，`useLayoutEffect` 在每次光标/menu 状态变化后同步坐标。翻转：估算菜单高度，下方空间不足且上方放得下时翻到光标上方。

- 曾选 Radix Popover（受控 + `PopoverAnchor` + `onOpenAutoFocus` 阻止抢焦点），实施时发现其定位仅在 open 翻转 / content resize / window resize / scroll 时重算——**锚点随光标持续移动的场景无法跟随**，光标一动弹窗滞留原位。Radix 无强制重定位公开 API，故放弃。
- 备选：`@floating-ui/dom` autoUpdate——又一次幽灵依赖问题（radix-ui 聚合包不直接暴露），引入新依赖不值得；自绘定位核心仅十几行。
- 焦点策略：浮层不抢焦点（无 focusable 元素，选项用 `onMouseDown={e => e.preventDefault()}` 阻止 textarea 失焦 + `onClick` 选择）；Esc 仅关弹窗不关宿主 Dialog（拦截机制见下）；点击浮层外（document pointerdown）关闭。
- **Esc 拦截（实施修订）**：实测 Radix Dialog（DismissableLayer）的 Escape 监听挂在 **document 捕获阶段**，先于 textarea 目标层执行，`onKeyDown` 里 stopPropagation 无法阻止其关闭宿主 Dialog。改为组件挂载期间常驻 **window 捕获**监听（早于 document），菜单 open（经 ref 读取，避免 `[menu]` 依赖的挂载时序窗口）时拦截 Escape：preventDefault + stopPropagation + 关闭菜单。textarea `onKeyDown` 的 Escape 分支保留为兜底。
- **Esc 后伪 onSelect 抑制（实施修订）**：Escape 关闭菜单后，React 会在 keyup 后聚合派发一次 onSelect（selection 实际未变），若放行会因 value/caret 未变（光标仍在 `/` 后）而立即重开菜单——实测会完全抵消 Esc 关闭。用一次性 `suppressNextSelectRef` 标志跳过紧随的这一次 onSelect。
- **首帧坐标 state 化 + transition 禁用（实施修订）**：初版浮层挂载时 style 初值 `{left:-9999, visibility:'hidden'}`，`positionLayer` 命令式定位后清 visibility，实测输入 `/` 时浮窗从屏幕左侧滑入光标位置。逐层排查结论：**真正根因是 CSS transition**——浮层的 `duration-75`（本意驱动 animate-in 动画时长）同时设置了 `transition-duration: 75ms`，而元素未声明任何 `transition-property`，CSS 初始值为 `all`，于是挂载后首帧定位产生的 `left: -9999 → 目标坐标`、`visibility: hidden → visible` 属性变化被串成 75ms 过渡动画（从屏幕外滑入）；后续 `positionLayer` 跟随光标的坐标更新也带 75ms 粘滞。修复为浮层加 `transition-none`（animate-in 的 animation 不受影响）。定位机制同时做了防御性加固：首帧坐标写入 `layerPos` state，浮层 style 恒为 `{left: layerPos?.left ?? -9999, visibility: layerPos ? 'visible' : 'hidden'}`，layout effect 首帧读真实 `offsetHeight` 计算 flip 后 `setLayerPos`，坐标与 visible 同一次 render 原子生效（measure-and-adjust escape hatch，对该处 lint 规则局部禁用）——任何中间时刻浮层要么不可见要么在正确坐标；后续跟随仍由 `positionLayer` 命令式写入。`layerPos` 重置放在 `syncMenuFromCaret` 事件处理器内（新开菜单时置 null），避免 effect 内 setState 级联。验证手段：逐帧采样浮层 `getBoundingClientRect` + `elementFromPoint` 命中检测（读 inline style 看不到 transition 造成的渲染值渐变，是首轮流排查的盲区）。

### D3. 触发检测：受控 onChange 重算 + selection 快照

不监听 `selectionchange`（全局事件、与 React 受控更新时序易错配）。每次 textarea `onChange`/`onKeyUp`/`onClick` 后调用纯函数 `detectSlashQuery(value, selectionStart)`：从光标向前找最近的 `/`，且该 `/` 位于行首或前一字符是空白，且 `/` 到光标之间无空白/换行 → 返回 `{ startIndex, query }`，否则 null。返回非 null 即开弹窗。

- IME：`onCompositionStart` 置 `isComposing=true`，`onCompositionEnd` 复位并重算；composition 期间跳过检测，避免中文输入法候选确认误触发。
- `onKeyDown` 在弹窗 open 时拦截 `ArrowUp/ArrowDown/Enter/Tab`（preventDefault，交给弹窗导航）；`Escape` 仅关弹窗（主拦截在 window 捕获监听，见 D2；此处为兜底），防止关闭宿主 Dialog；其余按键放行。

### D4. 选中替换：复用受控状态而非 DOM 直改

选中片段后基于 `value` 与 `startIndex` 计算 `next = value.slice(0, startIndex) + content + value.slice(selectionStart)`，走 `onChange` 受控更新（SafetyRules 场景即 `updateField('prompt', next)`），rAF 后 `textarea.setSelectionRange(startIndex + content.length)` 恢复焦点与光标。不直接改 DOM value（React 受控组件反模式）。

### D5. 组件形态：render-prop 包装组件

`PromptSnippetMenu` 作为受控 textarea 的包装组件（`children: (props) => textarea` 的 render-prop，或 `textarea` 插槽 + `value/onChange` 透传），内部管理 mirror、弹窗、键盘导航状态。SafetyRules 页面把现有 `<Textarea>` 包进去即可，表单状态流不变。

- 备选：自定义 hook（`useSlashMenu`）+ 页面手动接线——页面侧样板代码多（mirror 节点、事件拆分都要页面自理），包装组件封装度更高。

### D6. 无匹配空态

query 无命中时弹窗保持打开并显示「无匹配片段」占位行（不可选中），用户删改 query 即恢复——比自动关闭更可预期。

## Risks / Trade-offs

- [mirror 样式与 textarea 排版不一致导致定位偏移] → mirror 复制一份与 Textarea 组件相同的 class 集合（从 `textarea.tsx` 提取共享样式常量或直接复制完整 className 字符串），加 `box-sizing:border-box`；实现后用多行长文本 + 窄容器（拖窄 Dialog）实测偏移。
- [Radix Dialog 焦点陷阱与 Popover portal 冲突] → Popover 无 trigger（受控 + anchor），`onOpenAutoFocus` 阻止聚焦，`onInteractOutside` 不用（点击 textarea 本体即我们的宿主，不能被当 outside 关闭后丢输入）。实测 Dialog 内 Esc/Tab 行为。
- [中文输入法 composition 误触发] → D3 的 isComposing 门控；实测微软拼音输入 `/` 直接上屏的场景（此时是正常 onChange，可正常触发——这正是期望行为）。
- [片段后续后端化时组件耦合] → 组件仅依赖 `snippets: SafetySnippet[]` prop，数据来源切换无感。
- [弹窗遮挡输入框下方内容] → Popover `collisionPadding` + 上下自动翻转（Radix 内置 collision detection）；列表最多 2 项，高度可控。
