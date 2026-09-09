# 模型供应商图标来源

本目录中的品牌图标仅用于在 LLM Guardian 中准确标识兼容的模型服务提供商。各品牌名称、商标与图标归对应权利人所有；本项目与这些供应商不存在官方合作、赞助、授权或背书关系。

所有图标统一取自 [lobe-icons](https://github.com/lobehub/lobe-icons) 的静态 SVG 资产包 `@lobehub/icons-static-svg@1.95.0`（MIT License，npm 分发），于 2026-09-06 获取。均为 `viewBox="0 0 24 24"`：

- **彩色变体**（`-color`）：path 自带固定品牌色 fill（DeepSeek `#4D6BFE`），深浅色主题下保持品牌原色。
- **单色变体**（mono）：`fill="currentColor"`，内联渲染后随应用深浅色主题切换前景色（OpenAI 与 Z.ai 官方即为单色品牌，包内无彩色变体；Kimi 彩色变体主体为白色字形，浅色背景下不可见，故改用其单色变体）。

纳入仓库的 SVG 保持包内原始字节，未裁切、拉伸或重写 path；渲染尺寸由应用统一控制。

- 包来源：<https://www.npmjs.com/package/@lobehub/icons-static-svg>
- 许可证：<https://github.com/lobehub/lobe-icons/blob/master/LICENSE>

## 文件清单

| 文件 | 供应商 | 变体 | SHA-256 |
| --- | --- | --- | --- |
| `openai.svg` | OpenAI | 单色（currentColor） | `A595DF6B423920C67A7F8F73C063E4BFB72D415948097B6CAC063A2366BB5186` |
| `deepseek.svg` | DeepSeek | 彩色（`#4D6BFE`） | `DEBA5F98A5C1796E20FCAC3149BCD7EB8A32F0BDD04D048819400B1F28BD1439` |
| `kimi.svg` | Moonshot Kimi（Kimi 产品 logo） | 单色（currentColor） | `ED08131B46ACF70E6E2144ECEB775E74098B58EA65FA21EAEE04BE7B05CFE63B` |
| `zai.svg` | 智谱 AI / 智谱 AI Coding Plan（Z.ai 品牌 logo） | 单色（currentColor） | `E748CB5108CE37B116D7A5BA97D37E0AE97EADF6849B0DE11AFB248E244A01E1` |

## 自定义供应商

自定义及未知供应商不使用第三方品牌资源，固定使用项目已有 `lucide-react` 提供的 `BlocksIcon`。Lucide 图标采用 ISC License。
