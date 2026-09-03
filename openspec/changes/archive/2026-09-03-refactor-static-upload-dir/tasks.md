# Tasks: refactor-static-upload-dir

> 实施注记：任务组 1-3 为原子批次（Settings 加字段、热更组收窄、消费点切换必须同批完成，否则中间态不可运行）；组 4-5 依赖组 1+2。批次末统一运行测试验证。
>
> 实施补充记录：
> - 3.2 实际改动点为 `upload_to_oss`/`list_files`/`batch_set_public_acl` 三处 `storage_settings.get("oss_upload_dir") or "uploads"` → `settings.OSS_UPLOAD_DIR`；`generate_oss_file_name`/`build_oss_file_url` 不直接读目录（前缀由调用方拼接），无需改动。
> - 5.2 `test_multipart_uploads.py` 经验证无需改动：其 storage mock 与断言不涉及目录键。
> - 6.2 补充验证：POST storage 携带目录键后被 schema extra=ignore 静默忽略，DB payload 保存后仍为 7 键（无污染）；上传落盘 `storage/uploads/...` 与 `LOCAL_UPLOAD_DIR` 一致。
> - 最终测试：85 passed（新增 4 个 Settings 目录校验用例）。

## 1. 静态配置定义

- [x] 1.1 `app/settings/config.py`：`LOGS_ROOT` 相邻区新增 `LOCAL_UPLOAD_DIR`、`OSS_UPLOAD_DIR`（`str = Field(default="uploads")`），带 `field_validator`（strip、非空、禁止绝对路径与 `..` 段）；`print_startup_info` 顺带打印两个目录值
- [x] 1.2 `.env.example` 新增两个配置示例（含注释：属静态配置，修改需重启；本地/OSS 独立，默认可相同）

## 2. 热更组与契约收窄（原子批次）

- [x] 2.1 `app/schemas/runtime_config.py`：`StorageRuntimeSettings` 删 `local_upload_dir`、`oss_upload_dir`（9→7 字段）
- [x] 2.2 `app/schemas/system_settings.py`：`StorageSettingsUpdate`/`StorageSettingsDetail` 删两字段；`normalize_text` validator 的字段清单删两项；目录专用 validator 整体删除
- [x] 2.3 `app/services/system_setting_service.py`：`get_runtime_storage_settings()` 删 `local_url_prefix` 派生补齐逻辑（直接返回 7 键 model_dump）；`build_storage_detail` 删 `local_url_prefix` 传参与 `build_local_url_prefix` 静态方法
- [x] 2.4 `ensure_defaults` 无需改动（播种值随 `build_default_storage_payload` 自动收窄为 7 键）——验证确认即可

## 3. upload_service 消费点切换（原子批次）

- [x] 3.1 `generate_local_path`：落盘 `fs_path` 与 URL 前缀改从 `settings.LOCAL_UPLOAD_DIR` 派生（`f"/static/{settings.local_upload_dir.strip('/')}"`）
- [x] 3.2 OSS 路径：`upload_to_oss`、`generate_oss_file_name`、`build_oss_file_url`、`list_files` 的对象前缀/列举前缀改读 `settings.OSS_UPLOAD_DIR`
- [x] 3.3 `delete_local_file` 剥 `/static/` 前缀逻辑保持不变（验证旧 URL 兼容性即可）；全文件 rg 确认无 `local_upload_dir`/`oss_upload_dir` 字典键残留读取

## 4. 前端清理

- [x] 4.1 `web/src/pages/SystemSettings/index.jsx`：`defaultStorageValues`、field 定义（line 95/105）、校验（163/164）、回填（283/290/506/513）、required 逻辑（1019/1039）删除目录两项
- [x] 4.2 `cd web && pnpm lint && pnpm build` 通过

## 5. 测试适配

- [x] 5.1 `app/tests/test_system_settings.py`：storage 键数与字段断言改 7 键；`assertNotIn("local_upload_dir"/"oss_upload_dir"/"local_url_prefix")`；`update_storage` 用例删目录字段
- [x] 5.2 `app/tests/test_multipart_uploads.py`：storage mock dict 与断言同步（目录相关键删除；本地路径期望值改由 settings 派生）
- [x] 5.3 `app/tests/test_settings.py`：新增两个静态目录字段的默认值与非法值校验用例
- [x] 5.4 全量 `uv run python -m pytest app/tests` 通过

## 6. 端到端验证

- [x] 6.1 `uv run python -m app bootstrap`：已有 storage_config 记录（9 键）不被重写；上传新文件落 `settings.LOCAL_UPLOAD_DIR` 目录
- [x] 6.2 serve 冒烟：storage GET 返回 7 键（无目录、无 `local_url_prefix`）；上传文件 200 且落盘目录与 `.env` 一致；PUT storage 携带 `local_upload_dir` 键无效果
- [x] 6.3 对照 `specs/runtime-config/spec.md` delta 逐条复核；rg 终验：`local_upload_dir|oss_upload_dir|local_url_prefix` 在热更链路（runtime_config/system_settings schema/service/storage 路由）零残留，仅存于 `Settings` 定义、`upload_service` 静态读取与 `.env.example`
