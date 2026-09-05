# Tasks: feat-safety-rule-model-pages

## 1. 规则管理页

- [x] 1.1 `web/src/pages/SafetyRules/index.tsx` 覆写：Tabs 过滤（全部/基础/AI）+ 表格（状态 Switch/名称/类型 badge/对象 badge/引用 N 个代理/更新时间/操作）+ 空态
- [x] 1.2 两步新建向导：Step1 五类型卡片 → Step2 动态表单（新建可返回重选，编辑类型锁定）
- [x] 1.3 公共字段：名称/判定对象 segmented（输入 blue、输出 violet）/启停
- [x] 1.4 类型表单：词表（any/all + mono textarea 行计数 + 导入 .txt）/模式（预定义 select + 自定义正则失焦校验）/长度（number≥1）/JSON（说明文案）/AI（模型单选空态引导 + 强度滑块 + 提示词 + 片段光标插入）
- [x] 1.5 违规判定 radio（仅基础四类）+ 编辑回填反解 + 提交构造判别联合
- [x] 1.6 删除确认（从 N 个代理解绑）+ 启停即时切换

## 2. 安全模型页

- [x] 2.1 契约补齐：SafetyModelCreatePayload 加 api_key?，mock 存储不回显、空值保持
- [x] 2.2 `web/src/pages/SafetyModels/index.tsx` 覆写：表格（名称/提供商徽标/模型 ID mono/被引用/创建/操作）+ 编辑弹窗（提供商联动）+ 删除 409 toast + 空态

## 3. 验证

- [x] 3.1 三绿：pnpm typecheck / lint / build（typecheck 0 错 / lint 0 错 / build 481ms，SafetyRules chunk 25.5KB）
- [ ] 3.2 agent-browser 冒烟（终验统一执行：四页全交互 + console 无 error）

## 实施注记

- 实现于 2026-09-04。SafetyRules ~830 行（两步向导 + 五类型动态表单 + buildConfig/buildFormValues 判别联合构造与反解）；SafetyModels ~380 行。
- 强度滑块采用 input[range] 0-2 + green→amber→red 渐变轨道（webkit/moz 前缀），UI 不出现任何分数数值，档位 label 可点选，说明文案「越靠右审核越严格，拦截越灵敏」。
- 片段插入：textarea ref selectionStart/End 切片插入 + requestAnimationFrame 重聚焦恢复光标。
- AI 表单 models 空态：虚线框卡片 + 「前往安全模型页」按钮（关闭弹窗并 navigate('/safety/models')）。
- 3.2 冒烟与步骤 1/2 的延后冒烟合并至终验统一执行（含 /safety/rules Tabs 过滤、两步向导、词表计数、正则失焦校验、AI 强度滑块与片段插入、编辑类型锁定；/safety/models 编辑联动与被引用删除 409 toast）。
