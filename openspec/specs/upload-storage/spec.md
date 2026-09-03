# upload-storage Specification

## Purpose
TBD - created by archiving change refactor-upload-storage. Update Purpose after archive.
## Requirements
### Requirement: 存储后端策略化

上传服务 SHALL 将本地存储与对象存储实现为独立的后端策略类，编排层按 provider 分发，公共 API 与用户可见行为保持不变。

#### Scenario: 本地存储后端独立实现

- **WHEN** `provider=local` 时执行上传/列举/删除/ACL 操作
- **THEN** `LocalStorageBackend` 承载落盘（`storage_root_path`/`LOCAL_UPLOAD_DIR`）、URL 构建（`/static/` 前缀或 `local_full_url` 替换）、路径剥离删除逻辑，本地模式列举返回 `[]`、ACL 返回「当前未启用对象存储」

#### Scenario: 对象存储后端独立实现

- **WHEN** `provider=oss` 时执行上传/列举/删除/ACL 操作
- **THEN** `OssStorageBackend` 承载 bucket 构建、凭证校验、object key 构造（`OSS_UPLOAD_DIR`/file_type/日期分段）、public-read ACL header、文件 URL 构建；`oss2` 条件 import 与 `OSS_AVAILABLE` 常量驻留后端模块

#### Scenario: 后端无状态且配置即时生效

- **WHEN** 后端任一方法被调用
- **THEN** 所需 `storage_settings`（7 键运行时配置）由编排层当次传入，后端不持有配置副本，凭证热更后下一次操作即用新值

#### Scenario: 兼容入口保留

- **WHEN** 调用 `UploadService.upload_to_oss(file_content, oss_file_name, file_type)`（历史签名）
- **THEN** 内部按当前 provider 分发到对应后端的 `put`，返回值与 URL 格式与重构前一致

### Requirement: 上传链路领域异常

上传服务与存储后端 SHALL 使用领域异常（`UploadValidationError`/`UploadOperationError`/`AuthorizationError`）表达错误，不直接抛出 `HTTPException`，状态码与 detail 文案与重构前逐字一致。

#### Scenario: 输入校验错误

- **WHEN** 上传文件格式不支持、超过 10MB、未提供文件或超过批量上限
- **THEN** 抛出 `UploadValidationError`（HTTP 400），detail 文案与重构前一致

#### Scenario: 后端操作失败

- **WHEN** 本地写盘、OSS 读写、列举、ACL 设置抛出底层异常
- **THEN** 包装为 `UploadOperationError`（HTTP 500），detail 文案与重构前一致

#### Scenario: 权限检查保持

- **WHEN** 非超级用户调用 `set_public_acl`
- **THEN** 抛出 `AuthorizationError`（HTTP 403），文案「只有管理员才能执行此操作」

### Requirement: 行为不变量

重构 SHALL 保持以下用户可见不变量：本地与 OSS 的 URL 格式、目录分段结构、头像 WebP 转换参数、错误状态码与文案。

#### Scenario: 本地与 OSS URL 格式不变

- **WHEN** 本地上传成功
- **THEN** URL 为 `/static/{LOCAL_UPLOAD_DIR}/{file_type}/{YYYYMMDD}/{filename}`，配置 `local_full_url` 时替换为完整域名前缀
- **WHEN** OSS 上传成功
- **THEN** URL 为 `https://{bucket_domain}/{key}`（配置自定义域名时）或 `https://{bucket}.{endpoint}/{key}`，object key 带 public-read ACL

#### Scenario: 单元与回归测试全绿

- **WHEN** 运行 `uv run python -m pytest app/tests`
- **THEN** 全部通过（98 基线 + 新增后端单元测试），无跳过

