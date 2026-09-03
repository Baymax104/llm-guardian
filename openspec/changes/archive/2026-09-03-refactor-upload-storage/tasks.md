# Tasks: refactor-upload-storage

> 实施注记：组 1-3 为原子批次（后端新建、异常新增与 service 重写必须同批完成）；组 4 依赖组 1-3。
>
> 实施补充记录：
> - 行数变化：upload_service.py 558 → 242 行（编排层），新增 storage_backends.py 271 行。
> - 冒烟补充：upload 路由的 delete 为 `DELETE /delete?file_key=...`（query 参数），list 为 `GET /list`。
> - 测试基线：109 passed（98 + 新增 test_storage_backends.py 11 用例）。

## 1. 领域异常与存储后端

- [x] 1.1 `app/core/exceptions.py`：新增 `UploadValidationError`（400）与 `UploadOperationError`（500），沿用 `CustomHTTPException` 基类模式
- [x] 1.2 新建 `app/services/storage_backends.py`：`oss2` 条件 import + `OSS_AVAILABLE` 迁入；`LocalStorageBackend`（`put`/`list`/`delete`/`set_public_acl`，含 `generate_local_path`/`ensure_storage_directory` 迁入）；`OssStorageBackend`（同接口，含 `build_oss_bucket`/`validate_object_storage_config`/`build_oss_file_url`/`generate_oss_path` 迁入）；异常全部使用领域异常，文案逐字保留

## 2. UploadService 瘦身（原子批次）

- [x] 2.1 重写 `app/services/upload_service.py`：构造组合两个后端实例；保留 `get_file_extension`/`get_storage_settings`/`is_object_storage_enabled`/`is_local_file_key`/`generate_oss_file_name`/`convert_avatar_to_webp`/`check_image_file`/`check_file`（后三者异常换领域异常）；`upload_to_oss` 保留签名改为分发；`upload_image`/`upload_avatar`/`upload_files`/`list_files`/`delete_file`/`set_public_acl`/`set_object_public_acl` 编排化；删除迁走的实现（`upload_to_local`/`build_oss_bucket`/`validate_object_storage_config`/`build_oss_file_url`/`generate_oss_path`/`generate_local_path`/`ensure_storage_directory`/`delete_local_file`）
- [x] 2.2 批次验证：容器可导入、`uv run python -m pytest app/tests` 无新增失败（storage 两用例预期失败）

## 3. 行为不变量核对（原子批次）

- [x] 3.1 对照 design.md D5 不变量清单逐项检查新代码（URL 格式/目录分段/WebP 参数/public-read header/错误文案）

## 4. 测试适配与新增

- [x] 4.1 `app/tests/test_system_settings.py`：`upload_to_local` patch → `upload_service.local_backend.put`；`OSS_AVAILABLE` patch 路径 → `app.services.storage_backends`
- [x] 4.2 新建 `app/tests/test_storage_backends.py`：本地 put 落盘与 URL（相对/`local_full_url`）、本地 delete 前缀剥离、OSS put object key 与 header（mock bucket）、OSS 配置缺失校验文案
- [x] 4.3 全量 `uv run python -m pytest app/tests` 通过

## 5. 端到端验证

- [x] 5.1 serve 冒烟：上传头像返回 `.webp` URL 且落盘 `storage/uploads/avatar/...`；文件列表/删除接口行为正常
- [x] 5.2 对照 spec.md 逐条复核；rg 终验：`upload_service.py` 无 `HTTPException`/`oss2`/`put_object` 残留
