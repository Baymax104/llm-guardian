## 1. 组件实现

- [x] 1.1 新建 `web/src/components/PromptSnippetMenu.tsx`：render-prop 包装组件骨架（props: `snippets`、`value`、`onChange`、`textarea` 渲染插槽），mirror div 结构与 Textarea 样式同步
- [x] 1.2 实现触发检测纯函数 `detectSlashQuery(value, selectionStart)`（行首/空白后边界 + query 内无空白），含 IME composition 门控（onCompositionStart/End）
- [x] 1.3 实现光标像素定位：mirror 渲染光标前文本 + marker span，marker 坐标驱动浮层定位（自绘 fixed portal 浮层 + layout effect 写 style，见 design.md D2 修订）
- [x] 1.4 实现片段列表 UI：过滤（label/key 不区分大小写子串）、`role=listbox/option` + `aria-activedescendant`、无匹配空态
- [x] 1.5 实现键盘导航与选中替换：onKeyDown 拦截 ↑↓/Enter/Tab/Esc（Esc stopPropagation），选中后经 onChange 替换 `/`+query 为片段全文并恢复光标

## 2. 页面接入

- [x] 2.1 `SafetyRules/index.tsx`：移除「插入片段」DropdownMenu 及相关导入（dropdown-menu、ChevronDownIcon），提示词 Textarea 接入 `PromptSnippetMenu`（绑定 `modalValues.prompt` / `updateField('prompt', ...)`，移除 insertSnippet 与 promptRef）
- [x] 2.2 提示词 Field 下新增 FieldDescription「输入 / 可快速插入内置提示词片段」（保留原 placeholder 或融合）

## 3. 文档与校验

- [x] 3.1 更新 `docs/UI设计1.0.md` 248-258 行与 395 行附近：交互描述改为 `/` 斜杠命令弹窗（附录 A 片段文案不变）
- [x] 3.2 `pnpm lint` 与 `pnpm build` 通过

## 4. 浏览器验证（playwright-cli）

- [x] 4.1 基础触发与插入：新建 AI 规则，提示词框输入 `/` 弹窗出现且锚定光标；`↓`+`Enter` 选中「暴力危险内容」全文展开、光标在文本末尾；点击方式选中「越狱防护」同样生效
- [x] 4.2 过滤与空态：输入 `/越` 仅显示「越狱防护」；输入 `/xyz` 显示空态；删字符恢复列表
- [x] 4.3 边界场景：`https:/` 不触发；行中空白后 `/` 触发；`Esc` 只关弹窗不关 Dialog；选中后 textarea 保有焦点
- [x] 4.4 深浅主题弹窗渲染正常（portal 层级、自动翻转），console 无 error；验证后清理进程与浏览器
