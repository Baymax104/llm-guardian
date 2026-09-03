# Proposal: refactor-static-upload-dir

## Why

上传目录（`local_upload_dir` / `oss_upload_dir`）是存储布局配置：决定文件在磁盘与对象桶中的落盘位置。它们目前位于热更新配置组（系统设置页保存即替换 RuntimeConfig 引用），但「保存即生效」的页面心智契约与其实际语义不符——保存后只有**新**文件写入新目录，旧文件留在原地形成目录树分裂，OSS 侧 `list_files` 更是立即丢失旧前缀下的对象可见性（幽灵文件）。目录名的真实变更频率是部署级（接近零），属于配置域与变更频率的错配，应遵循已确立的架构规则「文件系统布局类配置 = 静态域」（与 `LOGS_ROOT`、`DEBUG` 等先例一致）。

## What Changes

- `app/settings/config.py` 新增两个静态配置 `LOCAL_UPLOAD_DIR`、`OSS_UPLOAD_DIR`（默认均 `uploads`），置于存储布局区（`LOGS_ROOT` 相邻）；迁移现有热更字段的校验语义（strip / 非空 / 禁止绝对路径与 `..`）到 Settings 构造期校验，启动时 fail-fast
- `.env.example` 新增上述两个配置示例
- `app/schemas/runtime_config.py`：`StorageRuntimeSettings` 从 9 字段收窄至 7 字段（删 `local_upload_dir`、`oss_upload_dir`）
- **BREAKING** `app/schemas/system_settings.py`：`StorageSettingsUpdate` / `StorageSettingsDetail` 删除 `local_upload_dir`、`oss_upload_dir` 字段及对应 validator；storage GET 响应不再回显目录（页面不出现「看得见改不了」的字段，`.env` 为唯一事实源）
- **BREAKING** `get_runtime_storage_settings()` 输出删除派生键 `local_url_prefix`（前端零消费），响应契约收窄至 7 键；`upload_service` 内部直接从静态 `settings` 派生 URL 前缀
- `app/services/upload_service.py`：`generate_local_path`、OSS 对象前缀（`upload_to_oss` / `generate_oss_file_name` / `build_oss_file_url`）、`list_files` 列举前缀全部改读静态 settings；`delete_local_file` 剥 `/static/` 前缀逻辑保持不变（天然兼容历史任意目录的旧 URL）
- `ensure_defaults()` 播种 storage_config 收窄至 7 键
- 前端 `web/src/pages/SystemSettings/index.jsx`：删除「本地上传目录」「上传目录」两个输入框及其校验、回填、required 逻辑
- **BREAKING**（部署）：已有 DB 记录中的目录值升级后被忽略，回落 `.env`/出厂默认——升级前须将当前生效目录写入 `.env`

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `runtime-config`：storage 组边界收窄——上传目录两项从运行时热更配置移出，划归静态启动配置；storage 响应契约收窄（7 键，无目录回显、无派生键）。该能力由 `refactor-config-separation` 引入（已实施完成，尚未 archive），本变更为其规格修订。

## Impact

- **代码**：`app/settings/config.py`、`app/schemas/runtime_config.py`、`app/schemas/system_settings.py`、`app/services/upload_service.py`、`app/services/system_setting_service.py`（播种与默认 payload）、`app/tests/`（storage 断言与 mock 调整）、`web/src/pages/SystemSettings/index.jsx`
- **API**：`GET/PUT /api/v1/system_settings/storage` 响应/请求体各删 2 键，GET 另删派生键 1 键（自用管理后台，无外部消费方）
- **部署**：`.env` 新增 2 个可选配置；无数据库 schema 迁移；无新依赖
- **回滚**：旧代码读时 merge 会兜底新 7 键 payload 缺失的目录键（回落旧默认），回滚安全
