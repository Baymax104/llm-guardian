# 设计：提供商目录与代理表单微调（1.1）

## D1 Kimi 图标单色化

Kimi 彩色标识主体为白色 K 字（辅以蓝色点缀），在浅色背景不可见。改为 `@lobehub/icons-static-svg@1.95.0` 的 mono 变体（`package/icons/kimi.svg`，`fill="currentColor"`），经 ProviderIcon 布局盒的 `text-foreground` 自动获得「浅色背景黑 / 深色背景白」。替换 `web/src/assets/providers/kimi.svg` 文件内容（文件名不变，导入零改动），`SOURCES.md` 更新哈希与变体说明。

## D2 提供商目录更新

- `zhipu` 条目 label「智谱 GLM」→「智谱 AI」（key 不变，存量数据无感）。
- 新增 `zhipu-coding` 条目：label「智谱 AI Coding Plan」，图标复用 zai 单色 SVG（同一资产导入引用），baseUrl `https://open.bigmodel.cn/api/coding/paas/v4`（智谱 Coding Plan 专属 OpenAI 兼容端点）。

## D3 代理表单

- 「上游 API Key」→「模型 API Key」（FieldLabel 与相关 sr-only/描述同步；后端字段名 `upstream_api_key` 不变）。
- 移除模型 ID FieldDescription「转发请求时替换 model 参数的上游模型标识」。
- Base URL Input 去除 `readOnly={!isCustomProvider}`；FieldDescription 改为「由所选提供商预填充，可按需修改」/自定义时「输入完整的 OpenAI 兼容地址」。切换提供商仍整体覆盖 base_url（预填充语义）。

## D4 版本号

`web/package.json` version 1.0.0 → 1.1.0；`pyproject.toml` version 0.1.0 → 1.1.0。无其他联动（未发现代码引用版本号做行为分支）。
