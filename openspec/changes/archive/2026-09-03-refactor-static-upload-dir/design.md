# Design: refactor-static-upload-dir

## Context

`refactor-config-separation` 刚完成配置职责分离：`.env` 静态域 + DB/`RuntimeConfig` 热更域（4 组 32 字段），并确立了「文件系统布局类配置 = 静态域」的判例（`LOGS_ROOT`、`DEBUG`、`LOG_ENABLE_ACCESS_LOG`、`TRUST_PROXY*`）。本次盘点发现 storage 组的 `local_upload_dir` / `oss_upload_dir` 是该规则的漏网项：

- 「保存即生效」的页面契约与实际语义不符：保存后仅**新**文件写入新目录，旧文件留原地（目录树分裂）；OSS 侧 `list_files` 以 `oss_upload_dir` 为列举前缀，保存后旧前缀对象立即从管理端列表消失（幽灵文件）
- 与 `storage_root_path`（静态）共同构成磁盘路径的两段分属两个配置域，心智模型割裂
- 页面配置全量盘点（32 字段）确认：其余字段均为真·立即生效，仅这两项为「假热更」

关键事实：`/static` 挂载的是 `storage_root_path` 整体（`application.py:106`），`delete_local_file` 剥 `/static/` 前缀后完整 join——删除链路天然兼容任意历史目录的旧 URL，静态化不破坏旧文件可删性。

## Goals / Non-Goals

**Goals:**

- 上传目录两项划归静态域：`.env` 新增 `LOCAL_UPLOAD_DIR` / `OSS_UPLOAD_DIR`（独立配置，默认均 `uploads`），Settings 构造期校验（strip/非空/禁绝对路径与 `..`），启动 fail-fast
- storage 热更组收窄至 7 字段（provider + 凭证/连接），响应契约同步收窄（删目录回显、删 `local_url_prefix` 派生键）
- `upload_service` 全部目录消费点改读静态 settings
- 前端删除两个目录输入框

**Non-Goals:**

- 不改动 `provider` 切换与 OSS 凭证热更能力（连接/凭证类保留热更域，泄露应急轮换场景成立）
- 不迁移历史文件、不做目录变更工具（改静态配置属运维操作，新目录下文件从零积累，旧文件按原 URL 继续可访问）
- 不处理多 worker RuntimeConfig 副本限制（沿用 `refactor-config-separation` 已知限制记录）

## Decisions

### D1：两个独立静态配置而非一个共享值

`LOCAL_UPLOAD_DIR` 与 `OSS_UPLOAD_DIR` 分开定义（用户拍板）。本地磁盘目录与 OSS 对象前缀是两个独立部署面的布局（本地由 Nginx/备份任务锚定，OSS 由桶内前缀规划锚定），共用一个值会在只想动一侧时误伤另一侧。默认值相同（`uploads`），仅作出厂建议。

**备选**：单 `UPLOAD_DIR` 两处派生——被否，隐式耦合两个部署面。

### D2：校验迁移到 Settings 构造期

现有 `StorageSettingsUpdate` 的 validator 语义（`normalize_text` 的 strip + 目录专用 validator 的非空/格式约束）搬入 `Settings` 的 `field_validator`，`pydantic-settings` 构造时即校验，与 `SECRET_KEY` prod 校验同一 fail-fast 模式。`.env` 值非法 → 启动报错，而非运行中表单报错。

### D3：storage GET 响应彻底删目录字段（不保留只读回显）

与 `debug`/`logs_root` 先例一致：页面不出现「看得见但改不了」的字段，`.env` 是目录的唯一事实源。**备选**：Detail 保留只读回显——被否，只读字段制造「为何改不了」的新困惑，且要求 schema/前端多维护一套只读展示。

### D4：`local_url_prefix` 派生键从响应契约删除

前端零消费（已 grep 验证），仅 `upload_to_local` 内部消费。静态化后 `generate_local_path` 直接以 `f"/static/{settings.local_upload_dir.strip('/')}"` 派生前缀，`get_runtime_storage_settings()` 输出收窄至模型 7 键，消除「响应带派生键」的特例——派生逻辑收敛到唯一消费现场。

### D5：`delete_local_file` 前缀剥离逻辑不动

现行逻辑剥 `/static/` 后保留完整相对路径 join `storage_root_path`，对历史任意目录的旧 URL 天然兼容。静态化改 `.env` 目录后，旧目录文件仍可按旧 URL 删除——不需要版本化前缀表。

### D6：DB 已有记录读时静默忽略目录键

pydantic `extra` 默认 ignore：旧 payload 中的 `local_upload_dir`/`oss_upload_dir` 键读入 `StorageRuntimeSettings` 时被丢弃，无需数据清洗迁移。回滚方向同样安全：旧代码的读时 merge 以旧默认兜底新 7 键 payload 缺失的目录键。

## Risks / Trade-offs

- [升级破坏点：DB 中目录值被忽略] → 升级前将当前生效目录写入 `.env`（本次变更的部署说明中显式提示；两值默认相同场景零操作）
- [误以为改 `.env` 目录会迁移文件] → 部署说明注明：新目录从零积累，旧文件按原 URL 继续可访问/可删除；如需归档迁移属运维操作
- [API 契约收窄对外部调用方的影响] → 自用管理后台、前端同仓同步改造，无外部消费方
- [测试面：storage 键数断言与 mock dict 需同步] → 任务中集中列出场点，全量 pytest 收口

## Migration Plan

1. 部署前：检查现网 system_setting 页面是否改过目录；改过则将生效值写入 `.env`（`LOCAL_UPLOAD_DIR` / `OSS_UPLOAD_DIR`）
2. 部署新代码 + 重启（无 DB 迁移，`ensure_defaults` 幂等，已存在 storage_config 记录不重写）
3. 验证：上传新文件落 `.env` 目录；旧文件 URL 仍 200；管理端 storage 设置页无目录输入框
4. 回滚：直接回退代码重启；DB payload 无需处理（读时 merge 兜底）

## Open Questions

（无——Q1 响应回显删除、Q2 派生键删除、D1 双配置独立，均已在提案阶段拍板）
