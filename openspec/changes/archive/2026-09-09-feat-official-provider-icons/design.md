## Context

`web/src/constants/llmProviders.ts` 当前以 `short` 与 `badgeClass` 描述五个供应商，`ProviderBadge` 将其渲染为彩色缩写圆标；代理与安全模型列表复用该组件，但两处配置弹窗的 Select 只显示供应商文字。既有规格已将缩写徽标定义为可被品牌 SVG 替换的 1.0 临时方案。

官方资源探索已确认：OpenAI 官方包提供黑白 `monoblossom.svg`；DeepSeek 官网提供方形鲸鱼 `favicon.ico`；Kimi 官方品牌仓库提供尺寸为 24×25 的 `k-only-light.svg` / `k-only-dark.svg`；智谱 BigModel 官网提供 32×32 的 `favicon.png`。项目已经依赖 `lucide-react`，可直接为自定义供应商使用 `BlocksIcon`。

本项目是个人开源、非商业项目。品牌图标只用于准确标识兼容的服务提供商，不用于应用自身品牌或暗示合作；资源仍须保持官方原貌并记录来源与权利归属。

## Goals / Non-Goals

**Goals:**

- 在代理和安全模型的列表、下拉选项及当前选中值中统一展示“图标 + 名称”。
- 直接使用可追溯的官方小尺寸资源，兼顾浅色/深色主题和 20–24px 场景下的清晰度。
- 为 `custom` 与未知供应商 key 提供稳定的 `BlocksIcon` 兜底，不产生空白或破图。
- 保持供应商目录为图标信息的单一事实来源，并维持现有表单和数据行为。

**Non-Goals:**

- 不增加、删除或重命名供应商，不修改默认 Base URL。
- 不修改 API、后端、数据库、mock 数据结构或已保存的 provider key。
- 不设计供应商图标上传或用户自定义图标能力。
- 不重新绘制、裁切、改色或动画化官方标志，也不使用运行时远程图标服务。

## Decisions

### D1：官方文件本地托管并保留原始字节

在 `web/src/assets/providers/` 保存 OpenAI 黑白 monoblossom SVG、DeepSeek 官网 favicon ICO、Kimi 黑白 K-only SVG、智谱官网 favicon PNG，并在同目录 `SOURCES.md` 记录原始 URL、访问日期、商标归属、使用目的和“无官方关联或背书”声明。实现 SHALL 通过 Vite 静态资源导入产生本地构建 URL，不热链官网。

这样可避免供应商 URL 变化、离线加载失败和第三方图标库版本漂移。备选方案 `@iconify/react` 虽已安装，但其品牌图形通常由第三方集合维护，且可能触发运行时网络请求，不作为官方资产来源。

### D2：使用图标描述联合类型，常量层不依赖 React 组件实例

`LlmProvider` 的 `short` / `badgeClass` 改为可判别的图标描述：品牌项保存 light/dark 资源 URL，自定义项保存固定的 Lucide 图标标识。`ProviderIcon` 负责把描述映射为 `<img>` 或 `BlocksIcon`；未知 key 直接走与 `custom` 相同的兜底。

该形态保持供应商目录为纯数据，避免在常量文件中存放 JSX/React 组件，同时让后续增加官方资源时无需修改各页面。

### D3：主题切换只选择官方版本，不变换官方颜色

OpenAI 与 Kimi 同时渲染官方 light/dark 文件，并用现有 Tailwind `dark` 选择器切换可见性。DeepSeek 和智谱使用其彩色透明方形资源，在两种主题共用。实现 MUST NOT 使用 `filter`、`fill: currentColor` 或修改 SVG path 的方式适配主题。

### D4：统一 24px 布局盒，按视觉重量微调实际尺寸

`ProviderIcon` 外层固定为 24×24px、不可收缩，内部资源使用 `object-contain`。OpenAI、DeepSeek、Kimi、智谱和 Blocks 的实际尺寸可在约 19–21px 内按视觉重量配置，但不得改变宽高比。图标与名称间距统一为 8px。

不再保留当前彩色圆形缩写底；否则会改变官方图标视觉并使智谱自身的六边形底重复嵌套。

### D5：复用展示组件并显式处理 Select 选中值

保留 `ProviderBadge` 的现有调用接口以缩小列表改动，其内部改用 `ProviderIcon`。两处表单的 Select 选项和 Trigger 中的当前选中值均使用同一套“图标 + 名称”展示，不依赖 Select 对复杂 Item children 的隐式文本推导。

图标与可见名称相邻时，图片使用空 `alt` 并标记 `aria-hidden`，避免辅助技术重复朗读；供应商名称仍是可访问名称。

### D6：未知 key 保留诊断信息

当历史数据或服务端返回目录外的 provider key 时，界面显示 `BlocksIcon` 与原始 key，而不是误标为“自定义”。显式 `custom` 才显示“自定义”。这既保证视觉兜底，也保留排查数据所需的信息。

## Risks / Trade-offs

- [DeepSeek 与智谱没有面向本场景的明确开源品牌授权] → 仅使用官网原始小图标作供应商识别，在来源说明中记录权利归属和无背书声明；若权利人要求移除，可独立替换为通用图标。
- [ICO/PNG 在高 DPI 下可能不如 SVG 锐利] → 使用官网提供的方形原始文件并限制在约 20px 展示，不放大或重新描摹；浏览器负责选择 ICO 内合适分辨率。
- [不同品牌图形的墨量不一致] → 使用统一布局盒和逐项视觉尺寸，而非统一强制拉满。
- [Select 的选中值与选项渲染可能不一致] → 通过共享展示组件显式渲染两处，并在键盘选择、深浅色主题下进行浏览器验证。
- [官方品牌资源将来更新] → `SOURCES.md` 固定来源与访问日期，后续更新可审计且无需改变组件接口。

## Migration Plan

1. 下载并核对官方资源，将原始文件和来源说明加入供应商资产目录。
2. 更新 `LlmProvider` 图标元数据并实现 `ProviderIcon`，随后迁移 `ProviderBadge`。
3. 更新代理和安全模型的 Select 选项及选中值展示。
4. 运行 lint/build，并在浏览器中验证浅色、深色、已知五项与未知 key 兜底。
5. 若出现视觉或构建回归，可回退组件与常量改动并恢复缩写徽标；provider 数据和后端无需迁移。

## Open Questions

无阻塞性问题。若未来将项目用于商业发行，应在发布前重新核验各品牌的最新使用条款或取得必要授权。

## 实施修订（归档前同步）

实施过程中资源方案有调整，最终实现与上文原始决策的偏差如下，以本节为准：

- **D1 修订——资源来源改为 lobe-icons 静态包**：未使用各官网 favicon（ICO/PNG）与官方仓库 light/dark 双文件；实际从 MIT 许可、零依赖的 `@lobehub/icons-static-svg@1.95.0` 取得四个品牌 SVG（`openai.svg`、`deepseek.svg`、`kimi.svg`、`zai.svg`）原样纳入 `web/src/assets/providers/`，`SOURCES.md` 记录包版本、MIT 许可与各文件 SHA-256。理由：位图 favicon 在 20px/高 DPI 下锐度不足且无法适配主题，该包提供 viewBox 24×24 矢量且许可清晰。Kimi 采用 Kimi 产品标识（K 标）而非 Moonshot 厂商标识，智谱采用 Z.ai 品牌标识。
- **D2 修订——asset 描述携带内联 SVG 字符串**：品牌项为单资源 `{kind:'asset', src}`，`src` 是经 Vite `?raw` 导入的内联 SVG 字符串，由 `ProviderIcon` 以 `dangerouslySetInnerHTML` 渲染——`<img>` 无法让 SVG 继承 `currentColor`，内联渲染是单色标识随主题变色的前提；也未引入 light/dark 双资源切换。
- **D3 修订——主题适配策略**：OpenAI 与 Z.ai 官方标识即单色，SVG `fill=currentColor`，经布局盒 `text-foreground` 随主题呈现深浅；DeepSeek 与 Kimi 官方标识为彩色（如 DeepSeek #4D6BFE、Kimi #1783FF），深浅主题共用品牌原色；未使用 `filter`、改 path 或双文件切换。
- **D4 修订——尺寸落地值**：布局盒 `size-6`（24px），官方 SVG 统一 `size-5`（20px，需 `!` important 覆盖 Radix Select 的 `[&_svg]:size-4`），`BlocksIcon` 19px / `strokeWidth 1.8` / `text-muted-foreground`。
