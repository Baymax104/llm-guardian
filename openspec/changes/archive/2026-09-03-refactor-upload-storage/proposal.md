# Proposal: refactor-upload-storage

## Why

`app/services/upload_service.py`（558 行）是当前最大的 service，承载九类职责：文件校验、命名生成、本地路径生成、OSS 路径生成、WebP 转换、本地写盘、OSS SDK 交互、URL 构建、列举/删除/ACL 管理。架构评审（P1-4）判定其为 God-class：

- **策略不可插拔**：本地与 OSS 两套存储策略的所有实现细节交织在同一个类中，`upload_to_oss` 名不副实（实为按 provider 分发的入口），新增存储后端（如 S3/MinIO）须修改编排方法本体。
- **HTTP 耦合**：约 15 处 `HTTPException` 直接抛出，service 层依赖 HTTP 语义，与项目已建立的领域异常体系（`RecordNotFoundError`/`InvalidParameterError`/`AuthorizationError`）不一致。
- **OSS SDK 细节外泄**：`build_oss_bucket`/`oss2.ObjectIterator`/ACL header 等实现细节与编排逻辑混排。

## What Changes

1. 新建 `app/services/storage_backends.py`：定义 `LocalStorageBackend` 与 `OssStorageBackend` 两个策略实现，统一 `put`/`list`/`delete`/`set_public_acl` 接口；后端方法接收 `storage_settings: dict` 参数保持无状态（凭证热更即时生效）；`oss2` 条件 import 与 `OSS_AVAILABLE` 迁入。
2. `app/core/exceptions.py` 新增 `UploadValidationError`（400）与 `UploadOperationError`（500）领域异常；upload 链路的 `HTTPException` 全部替换。
3. `UploadService` 瘦身为编排层：保留校验（`check_image_file`/`check_file`）、命名（`generate_oss_file_name`）、WebP 转换（`convert_avatar_to_webp`）与公共 API（`upload_image`/`upload_avatar`/`upload_files`/`list_files`/`delete_file`/`set_public_acl`/`get_storage_settings`），按 provider 分发到后端；`upload_to_oss` 保留为兼容入口（内部委托后端）。
4. 路由零改动：`upload/upload.py` 与 `base/profile.py` 消费的公共 API 签名不变。
5. 测试适配：`test_system_settings.py` 两个 storage 用例的 patch 目标迁移（`upload_to_local` → 后端 `put`；`OSS_AVAILABLE` patch 路径改为 `app.services.storage_backends`）。

### Non-Goals

- 不引入 `StorageBackend` 抽象基类的继承强制（用协议约定 + 类型注解即可，两实现鸭子类型）。
- 不将后端注册到 DI 容器：后端是无状态策略对象，由 `UploadService` 组合持有，非公共依赖。
- 不新增存储后端（S3/MinIO 仅作为未来可扩展性论证）。
- 不改存储配置契约（7 键 storage settings、`LOCAL_UPLOAD_DIR`/`OSS_UPLOAD_DIR` 静态配置均不变）。

## Impact

- **修改文件**：`app/services/upload_service.py`（重写瘦身）、`app/core/exceptions.py`（+2 异常）、`app/tests/test_system_settings.py`（patch 目标迁移）
- **新增文件**：`app/services/storage_backends.py`
- **不变**：路由层、容器、schema、前端、DB
- **风险**：上传/列举/删除/ACL 行为回归——通过单元测试（98 基线）+ serve 冒烟（上传返回 URL + WebP）+ Apifox 上传接口回归覆盖
