"""Storage backend strategies for the upload service.

Each backend is stateless: every method receives the current runtime
``storage_settings`` dict (7 keys) from the orchestrating ``UploadService``,
so credential hot-updates take effect on the next operation without any
cached copy living inside a backend.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Dict, List

from app.core.exceptions import UploadOperationError, UploadValidationError
from app.settings.config import settings

# Conditionally import oss2 and fall back to None when it is unavailable.
try:
    import oss2
    OSS_AVAILABLE = True
except ImportError:
    oss2 = None
    OSS_AVAILABLE = False


class LocalStorageBackend:
    """Filesystem-backed storage under ``settings.storage_root_path``."""

    async def put(self, file_content: bytes, filename: str, file_type: str, storage_settings: dict) -> str:
        """
        Write a file to the local storage tree and return its access URL.

        Raises:
            UploadOperationError: Raised when writing to disk fails.
        """
        try:
            local_storage_full_url = storage_settings["local_full_url"]
            fs_path, url_path = self.generate_local_path(file_type)

            file_path = os.path.join(fs_path, filename)

            with open(file_path, "wb") as f:
                f.write(file_content)

            if local_storage_full_url:
                relative_path = url_path[len("/static/") :].lstrip("/")
                file_url = f"{local_storage_full_url.rstrip('/')}/{relative_path}/{filename}"
            else:
                file_url = f"{url_path}/{filename}"

            return file_url
        except Exception as e:
            raise UploadOperationError(detail=f"上传到本地存储失败: {str(e)}")

    async def list(self, prefix: str | None, max_keys: int, storage_settings: dict) -> List[Dict]:
        """Local storage does not support listing; return an empty list."""
        return []

    async def delete(self, file_key: str, storage_settings: dict) -> bool:
        """
        Delete a local file by stripping the URL prefix from ``file_key``.

        Raises:
            UploadValidationError: Raised when the path has no known prefix.
            UploadOperationError: Raised when the deletion fails.
        """
        try:
            local_storage_full_url = storage_settings["local_full_url"].rstrip("/")

            if local_storage_full_url and file_key.startswith(local_storage_full_url):
                relative_path = file_key[len(local_storage_full_url) :].lstrip("/")
            elif file_key.startswith("/static/"):
                relative_path = file_key[len("/static/") :].lstrip("/")
            else:
                raise UploadValidationError(detail="无效的本地文件路径")

            full_path = os.path.join(settings.storage_root_path, relative_path)

            if os.path.isfile(full_path):
                os.remove(full_path)
                return True

            return False
        except UploadValidationError:
            raise
        except Exception as e:
            raise UploadOperationError(detail=f"删除本地文件失败: {str(e)}")

    async def set_public_acl(self, prefix: str | None, storage_settings: dict) -> Dict:
        """ACL management is an object-storage concept; report it as unavailable locally."""
        return {
            "success": False,
            "message": "当前未启用对象存储",
            "count": 0,
            "error_count": 0,
        }

    @staticmethod
    def ensure_storage_directory(path: str) -> None:
        """Create the storage directory only when it is actually needed."""
        os.makedirs(path, exist_ok=True)

    @classmethod
    def generate_local_path(cls, file_type: str = "common") -> tuple[str, str]:
        """
        Generate the local filesystem path and URL path for a file category.

        The upload directory comes from the static setting ``LOCAL_UPLOAD_DIR``.
        """
        today = datetime.now()
        date_str = today.strftime("%Y%m%d")  # Use a compact YYYYMMDD date format.
        local_upload_dir = settings.LOCAL_UPLOAD_DIR.strip("/")
        local_url_prefix = f"/static/{local_upload_dir}"

        fs_path = os.path.join(settings.storage_root_path, local_upload_dir, file_type, date_str)
        url_path = os.path.join(local_url_prefix, file_type, date_str).replace("\\", "/")

        cls.ensure_storage_directory(fs_path)

        return fs_path, url_path


class OssStorageBackend:
    """Aliyun OSS-backed storage."""

    async def put(self, file_content: bytes, filename: str, file_type: str, storage_settings: dict) -> str:
        """
        Upload a file to the bucket with public-read ACL and return its URL.

        Raises:
            UploadOperationError: Raised when the upload or config validation fails.
        """
        bucket = self.build_bucket(storage_settings)

        upload_dir = settings.OSS_UPLOAD_DIR
        oss_path = self.generate_oss_path(upload_dir, file_type)
        oss_file_path = os.path.join(oss_path, filename).replace("\\", "/")

        try:
            headers = {"x-oss-object-acl": "public-read"}
            bucket.put_object(oss_file_path, file_content, headers=headers)
            return self.build_file_url(storage_settings, oss_file_path)
        except Exception as e:
            raise UploadOperationError(detail=f"上传到对象存储失败: {str(e)}")

    async def list(self, prefix: str | None, max_keys: int, storage_settings: dict) -> List[Dict]:
        """
        Enumerate bucket objects under the upload directory.

        Raises:
            UploadOperationError: Raised when the listing fails.
        """
        try:
            bucket = self.build_bucket(storage_settings)

            upload_dir = settings.OSS_UPLOAD_DIR
            if prefix:
                full_prefix = os.path.join(upload_dir, prefix).replace("\\", "/")
            else:
                full_prefix = upload_dir

            result = []
            for obj in oss2.ObjectIterator(bucket, prefix=full_prefix, max_keys=max_keys):
                if not obj.key.endswith("/"):  # Exclude directory placeholders.
                    file_name = os.path.basename(obj.key)

                    result.append(
                        {
                            "name": file_name,
                            "url": self.build_file_url(storage_settings, obj.key),
                            "key": obj.key,
                            "size": obj.size,
                            "last_modified": obj.last_modified.strftime("%Y-%m-%d %H:%M:%S"),
                        }
                    )

            return result
        except Exception as e:
            raise UploadOperationError(detail=f"获取文件列表失败: {str(e)}")

    async def delete(self, file_key: str, storage_settings: dict) -> bool:
        """
        Delete a bucket object by key.

        Raises:
            UploadOperationError: Raised when the deletion fails.
        """
        try:
            bucket = self.build_bucket(storage_settings)
            bucket.delete_object(file_key)
            return True
        except Exception as e:
            raise UploadOperationError(detail=f"删除文件失败: {str(e)}")

    async def set_public_acl(self, prefix: str | None, storage_settings: dict) -> Dict:
        """
        Set public-read ACL on every object under the given prefix.

        Raises:
            UploadOperationError: Raised when the batch operation fails.
        """
        try:
            bucket = self.build_bucket(storage_settings)

            upload_dir = settings.OSS_UPLOAD_DIR
            if prefix:
                full_prefix = os.path.join(upload_dir, prefix).replace("\\", "/")
            else:
                full_prefix = upload_dir

            count = 0
            error_count = 0

            for obj in oss2.ObjectIterator(bucket, prefix=full_prefix):
                if not obj.key.endswith("/"):
                    try:
                        bucket.put_object_acl(obj.key, oss2.OBJECT_ACL_PUBLIC_READ)
                        count += 1
                    except Exception:
                        error_count += 1

            return {
                "success": True,
                "message": f"成功设置 {count} 个文件的ACL为公共读，失败 {error_count} 个",
                "count": count,
                "error_count": error_count,
            }
        except Exception as e:
            raise UploadOperationError(detail=f"设置文件ACL失败: {str(e)}")

    @staticmethod
    def validate_config(storage_settings: dict) -> None:
        """Fail fast with a descriptive message when the OSS config is incomplete."""
        if not OSS_AVAILABLE:
            raise UploadOperationError(detail="对象存储 SDK 不可用，请安装 oss2 或切换为本地存储")

        required_fields = {
            "oss_access_key_id": "AccessKey ID",
            "oss_access_key_secret": "AccessKey Secret",
            "oss_bucket_name": "Bucket 名称",
            "oss_endpoint": "Endpoint",
        }
        missing_fields = [label for field, label in required_fields.items() if not storage_settings.get(field)]
        if missing_fields:
            raise UploadOperationError(detail=f"对象存储配置不完整，缺少: {', '.join(missing_fields)}")

    @classmethod
    def build_bucket(cls, storage_settings: dict):
        """Build an authenticated oss2.Bucket from the runtime storage settings."""
        cls.validate_config(storage_settings)
        auth = oss2.Auth(storage_settings["oss_access_key_id"], storage_settings["oss_access_key_secret"])
        return oss2.Bucket(auth, storage_settings["oss_endpoint"], storage_settings["oss_bucket_name"])

    @staticmethod
    def build_file_url(storage_settings: dict, object_key: str) -> str:
        """Build the public URL for an object, preferring the custom bucket domain."""
        bucket_domain = storage_settings.get("oss_bucket_domain", "")
        if bucket_domain:
            return f"https://{bucket_domain}/{object_key}"
        return f"https://{storage_settings['oss_bucket_name']}.{storage_settings['oss_endpoint']}/{object_key}"

    @staticmethod
    def generate_oss_path(upload_dir: str, file_type: str = "common") -> str:
        """Generate a date-segmented object-storage path for a file category."""
        today = datetime.now()
        date_str = today.strftime("%Y%m%d")

        # Object storage always uses forward slashes.
        path = os.path.join(upload_dir, file_type, date_str)
        return path.replace("\\", "/")
