# Design: refactor-upload-storage

## Context

架构评审 P1-4：`UploadService` 558 行承载九职责，本地与 OSS 策略交织、~15 处 HTTPException 违反领域异常体系。存储配置已完成静态/运行时分离（storage settings 7 键热更、上传目录静态化），为策略化拆分提供了稳定输入。

消费方（约束公共 API 签名不变）：
- `app/api/v1/upload/upload.py`：`upload_image`/`upload_files`/`list_files`/`delete_file`/`set_public_acl`
- `app/api/v1/base/profile.py`：`upload_avatar`
- `app/tests/test_system_settings.py`：直调 `upload_to_oss`、patch `get_storage_settings`/`upload_to_local`、patch `app.services.upload_service.OSS_AVAILABLE`
- `app/tests/test_multipart_uploads.py`：patch 实例方法 `upload_avatar`/`upload_image`

## Goals

- 本地/OSS 存储策略拆为独立后端类，单一职责、可独立演进
- upload 链路解除 HTTP 语义耦合，统一领域异常
- 公共 API 与行为完全不变（URL 格式、目录结构、错误文案、状态码）

## Non-Goals

- 不做后端 DI 容器注册（无状态策略对象由 UploadService 组合）
- 不强制 ABC 继承（协议约定 + 鸭子类型）
- 不新增存储后端实现

## Decisions

### D1: 后端接口为四方法协议，方法接收 storage_settings 参数

```python
class LocalStorageBackend:
    async def put(self, file_content: bytes, filename: str, file_type: str, storage_settings: dict) -> str: ...
    async def list(self, prefix: str | None, max_keys: int, storage_settings: dict) -> list[dict]: ...
    async def delete(self, file_key: str, storage_settings: dict) -> bool: ...
    async def set_public_acl(self, prefix: str | None, storage_settings: dict) -> dict: ...
```

- **无状态**：后端不持有配置，每次调用由编排层传入最新 `storage_settings`（7 键 dict），凭证热更即时生效（与现状语义一致——现状每次上传 `await self.get_storage_settings()`）。
- `OssStorageBackend` 同签名。`put` 返回访问 URL；`list` 仅 OSS 有实现语义（本地返回 `[]`）；`set_public_acl` 本地返回「未启用对象存储」结果 dict（保持现状文案）。
- 迁入后端的实现细节：`build_oss_bucket`/`validate_object_storage_config`/`build_oss_file_url`/`generate_oss_path`（OSS 路径生成）、`generate_local_path`/`ensure_storage_directory`（本地路径生成）、`oss2` 条件 import + `OSS_AVAILABLE`。

### D2: 领域异常替换 HTTPException

`app/core/exceptions.py` 新增（沿用 `CustomHTTPException` 基类模式）：

- `UploadValidationError(CustomHTTPException)` → 400：文件格式/大小/空列表等输入校验（原 `check_image_file`/`check_file`/`upload_files` 的 400、`convert_avatar_to_webp` 的 400、`delete_local_file` 的「无效的本地文件路径」）
- `UploadOperationError(CustomHTTPException)` → 500：后端读写失败（原各处 `上传到本地存储失败`/`上传到对象存储失败`/`获取文件列表失败` 等 500）

错误 detail 文案逐字保留，用户可见行为不变。`set_public_acl` 的管理员检查保持 `AuthorizationError`（403，已有领域异常）。

### D3: UploadService 瘦身为编排层，保留兼容入口

- **保留方法**：`__init__`（组合 `self.local_backend = LocalStorageBackend()` / `self.oss_backend = OssStorageBackend()`）、`get_file_extension`、`get_storage_settings`（async，patch 点）、`is_object_storage_enabled`/`is_local_file_key`（staticmethod 分发谓词）、`generate_oss_file_name`（命名）、`convert_avatar_to_webp`（WebP，异常换 `UploadValidationError`）、`check_image_file`/`check_file`（校验，异常换 `UploadValidationError`）、公共 API 六个。
- **`upload_to_oss` 保留签名**（测试直调 + `upload_image`/`upload_avatar`/`upload_files` 内部调用）：内部实现改为取配置 → `is_object_storage_enabled` 分发 → `backend.put(...)`。
- **`_select_backend(storage_settings)`**：返回 `self.oss_backend if provider==oss else self.local_backend`。
- `list_files`/`delete_file` 同模式分发；`delete_file` 的 `is_local_file_key` 判定保留在编排层（跨后端路由逻辑属编排职责）。
- `set_public_acl(prefix, *, actor)` 权限检查保留编排层（认证属编排），委托 `oss_backend.set_public_acl`；`set_object_public_acl` 保留为无权限版本的兼容入口。

### D4: 测试 patch 点迁移

- `test_upload_to_oss_uses_local_storage_when_provider_is_local`：`patch.object(upload_service, "upload_to_local")` → `patch.object(upload_service.local_backend, "put", AsyncMock(...))`（断言语义不变：provider=local 分发到本地后端）。
- `test_upload_to_oss_rejects_incomplete_object_storage_config`：`patch("app.services.upload_service.OSS_AVAILABLE", True)` → `patch("app.services.storage_backends.OSS_AVAILABLE", True)`；断言 `UploadOperationError` 且文案不变（`assertRaisesRegex` 兼容，因 `CustomHTTPException` 继承 `HTTPException`）。
- `test_multipart_uploads.py` 的 `upload_avatar`/`upload_image` patch 不受影响（方法仍在编排层）。
- 新增后端单元测试（`test_storage_backends.py`）：本地 put 落盘与 URL 构建（相对/`local_full_url` 两种）、本地 delete 前缀剥离（`/static/` 与自定义域）、OSS put 构造 object key 与 public-read header（mock bucket）、OSS 配置校验缺失字段文案。

### D5: 行为不变量清单（回归基准）

- 本地 URL：`/static/{LOCAL_UPLOAD_DIR}/{file_type}/{YYYYMMDD}/{name}`；`local_full_url` 配置时替换前缀
- OSS URL：`https://{bucket_domain}/{key}` 或 `https://{bucket}.{endpoint}/{key}`；上传带 `x-oss-object-acl: public-read`
- 目录结构：`{OSS_UPLOAD_DIR}/{file_type}/{YYYYMMDD}/`；本地在 `settings.storage_root_path` 下
- 错误文案与状态码逐字保留；头像 WebP 转换（512px/quality 82）不变

## Risks / Trade-offs

- **风险**：拆分过程中行为漂移（URL/路径/文案）。缓解：D5 不变量清单逐项对照 + 新增后端单测锚定 + 冒烟对比。
- **权衡**：后端不入容器（少一层间接，但策略对象无法被外部替换注入）。接受：测试通过 patch 实例属性即可替换（`patch.object(upload_service.local_backend, "put")`）。

## Migration Plan

单次原子替换，无中间态、无 DB/契约影响、无部署动作。

## Open Questions

无。
