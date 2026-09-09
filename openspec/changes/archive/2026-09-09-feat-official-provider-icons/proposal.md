## Why

模型配置界面当前以 `OA`、`DS`、`MS`、`GLM`、`CU` 等缩写圆标区分供应商，识别性和品牌一致性不足；现有规格也已将该方案定义为 1.0 临时实现。现在已有可追溯的官方小尺寸资源，应统一替换列表和配置弹窗中的供应商视觉标识，并为自定义供应商提供稳定、清晰的通用图标。

## What Changes

- 将 OpenAI、DeepSeek、Moonshot Kimi、智谱 GLM 的缩写圆标替换为本地托管的品牌 SVG 资源（来自 MIT 许可的 `@lobehub/icons-static-svg`；Kimi 用产品标识、智谱用 Z.ai 标识），保持原始比例，单色标识以 `currentColor` 适配深浅主题、彩色标识保持品牌原色，不裁切、不拉伸、不通过 CSS 改色。
- 自定义供应商固定使用现有 `lucide-react` 的 `BlocksIcon`；未知供应商 key 复用该图标作为安全兜底，同时仍显示原始名称或 key。
- 统一供应商图标的尺寸、占位、文本间距和无障碍语义，覆盖代理列表、安全模型列表，以及两处新建/编辑弹窗中下拉选项和当前选中值。
- 在供应商目录中以图标元数据替代缩写与徽标色元数据，并收敛为可复用的供应商图标渲染组件。
- 将官方资源原样纳入前端静态资产，并记录来源、商标归属、非官方关联声明和访问日期；不在运行时热链第三方或供应商站点。
- 不修改供应商 key、显示名、默认 Base URL、表单联动、API payload、后端接口或持久化数据。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `safety-frontend-foundation`: 提供商目录从缩写徽标元数据改为官方图标元数据，并规定自定义及未知供应商的固定兜底图标。
- `safety-proxy-pages`: 代理列表及新建/编辑弹窗中的供应商展示统一使用供应商图标与名称。
- `safety-rule-model-pages`: 安全模型列表及新建/编辑弹窗中的供应商展示统一使用供应商图标与名称。

## Impact

- 前端常量与组件：`web/src/constants/llmProviders.ts`、`web/src/components/ProviderBadge.tsx`，以及新增或拆分出的供应商图标组件。
- 前端页面：`web/src/pages/Proxies/index.tsx`、`web/src/pages/SafetyModels/index.tsx`。
- 静态资源：新增供应商官方图标及来源说明文件。
- 依赖：复用已有 `lucide-react`；不新增 npm 依赖，不使用 Iconify 远程品牌资源。
- 验证：运行前端 lint/build，并通过浏览器在浅色和深色主题下检查两处列表、两处弹窗、五个供应商及未知 key 兜底。
