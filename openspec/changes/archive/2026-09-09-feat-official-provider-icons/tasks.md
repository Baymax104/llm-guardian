## 1. 官方资源与来源记录

- [x] 1.1 从 MIT 许可的 `@lobehub/icons-static-svg@1.95.0` 取得 OpenAI、DeepSeek、Kimi（Moonshot 产品标识）、Z.ai（智谱）四个品牌 SVG，以原始文件加入 `web/src/assets/providers/`
- [x] 1.2 新增供应商资产 `SOURCES.md`，记录包版本、MIT 许可、各文件 SHA-256、仅用于供应商识别及无官方关联或背书声明
- [x] 1.3 核对纳入仓库的文件哈希、画布尺寸和内容与官方来源一致，确认没有裁切、改色、拉伸或 path 重写

## 2. 供应商图标基础组件

- [x] 2.1 更新 `LlmProvider` 与 `llmProviders`，以可判别图标描述替代 `short` / `badgeClass`，保留现有 key、label、baseUrl 和表单联动契约
- [x] 2.2 实现可复用 `ProviderIcon`，支持官方 light/dark 资源、统一 24px 布局盒、逐项视觉尺寸、空 alt/aria-hidden，以及 `BlocksIcon` 自定义和未知 key 兜底
- [x] 2.3 更新 `ProviderBadge` 复用 `ProviderIcon`，保持现有调用接口，并确保未知 key 显示原始值而不是误标为「自定义」

## 3. 页面接入

- [x] 3.1 更新代理管理列表，使内置、自定义和未知供应商均按规格显示图标与名称
- [x] 3.2 更新代理新建/编辑弹窗，使 Select 选项与收起后的当前选中值复用相同供应商图标，同时保持 Base URL 和 API Key 行为不变
- [x] 3.3 更新安全模型列表及新建/编辑弹窗，使列表、Select 选项和当前选中值复用相同供应商图标，同时保持现有 CRUD 行为不变

## 4. 验证

- [x] 4.1 运行前端 ESLint 与生产构建，修复本次变更引入的类型、lint 或资源打包问题
- [x] 4.2 使用 `playwright-cli` 在浅色和深色主题下检查代理列表、安全模型列表及两处配置弹窗，覆盖五个目录供应商和未知 key 兜底，并确认无 console error
- [x] 4.3 检查最终 diff，确认没有新增图标依赖、远程运行时图标请求、后端/API 变更或无关修改
