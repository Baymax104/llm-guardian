# 任务：提供商目录与代理表单微调（1.1）

## 1. 提供商目录与图标

- [x] 1.1 下载 `@lobehub/icons-static-svg@1.95.0` 的 kimi mono SVG，替换 `web/src/assets/providers/kimi.svg`，更新 `docs/SOURCES.md` 哈希
- [x] 1.2 `llmProviders.ts`：「智谱 GLM」→「智谱 AI」；新增 `zhipu-coding`（label「智谱 AI Coding Plan」，zai 图标，baseUrl `https://open.bigmodel.cn/api/coding/paas/v4`）

## 2. 代理表单

- [x] 2.1 「上游 API Key」标签改「模型 API Key」（表单 label、placeholder、错误提示同步）
- [x] 2.2 移除模型 ID 下方 FieldDescription
- [x] 2.3 base_url 去除只读限制，FieldDescription 改为预填充可修改文案

## 3. 版本号

- [x] 3.1 `web/package.json` 1.0.0 → 1.1.0；`pyproject.toml` 0.1.0 → 1.1.0

## 4. 验证

- [x] 4.1 `pnpm lint` 与 `pnpm build` 通过
- [x] 4.2 playwright：浅/深主题下 Kimi 图标前景色切换；智谱 AI/智谱 AI Coding Plan 选项与预填充；base_url 二次编辑保存；表单文案核对；console 无 error
