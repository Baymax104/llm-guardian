"""Upload orchestration service.

Validation, naming, and image conversion live here; the actual storage
operations are delegated to pluggable backends (local filesystem or OSS)
selected by the runtime ``provider`` setting.
"""

from __future__ import annotations

import os
import uuid
from io import BytesIO
from datetime import datetime
from typing import Dict, List

from fastapi import UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.exceptions import AuthorizationError, UploadValidationError
from app.models import User
from app.services.storage_backends import LocalStorageBackend, OssStorageBackend
from app.services.system_setting_service import SystemSettingService


class UploadService:
    """File upload orchestrator (validation + naming + backend dispatch)."""

    def __init__(self, system_setting_service: SystemSettingService) -> None:
        self.system_setting_service = system_setting_service
        self.local_backend = LocalStorageBackend()
        self.oss_backend = OssStorageBackend()

    def get_file_extension(self, filename: str) -> str:
        """Return the file extension."""
        return os.path.splitext(filename)[1] if "." in filename else ""

    async def get_storage_settings(self) -> dict:
        """Return the in-memory runtime storage settings (no DB hit per upload)."""
        return await self.system_setting_service.get_runtime_storage_settings()

    @staticmethod
    def is_object_storage_enabled(storage_settings: dict) -> bool:
        return storage_settings.get("provider") == "oss"

    @staticmethod
    def is_local_file_key(file_key: str, storage_settings: dict) -> bool:
        local_full_url = storage_settings.get("local_full_url", "").rstrip("/")
        return file_key.startswith("/static/") or (local_full_url and file_key.startswith(local_full_url))

    def _select_backend(self, storage_settings: dict):
        """Return the storage backend matching the configured provider."""
        if self.is_object_storage_enabled(storage_settings):
            return self.oss_backend
        return self.local_backend

    def generate_oss_file_name(self, original_filename: str, extension_override: str | None = None) -> str:
        """Generate a stored filename based on the current time and a UUID."""
        ext = extension_override or self.get_file_extension(original_filename)
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_uuid = str(uuid.uuid4()).replace("-", "")[:8]
        return f"{timestamp}_{random_uuid}{ext}"

    def convert_avatar_to_webp(self, file_content: bytes, max_edge: int = 512, quality: int = 82) -> bytes:
        """
        Convert an avatar image to WebP and constrain the final dimensions.

        Raises:
            UploadValidationError: Raised when the image cannot be processed.
        """
        try:
            with Image.open(BytesIO(file_content)) as image:
                image = ImageOps.exif_transpose(image)

                if image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info):
                    image = image.convert("RGBA")
                else:
                    image = image.convert("RGB")

                image.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)

                buffer = BytesIO()
                image.save(buffer, format="WEBP", quality=quality, method=6)
                return buffer.getvalue()
        except UnidentifiedImageError as exc:
            raise UploadValidationError(detail="无法识别的图片文件") from exc
        except OSError as exc:
            raise UploadValidationError(detail="图片处理失败，请更换文件重试") from exc

    async def check_image_file(self, file: UploadFile) -> bytes:
        """
        Validate an uploaded image file.

        Raises:
            UploadValidationError: Raised when the file is invalid.
        """
        file_extension = self.get_file_extension(file.filename).lower()
        allowed_extensions = [".jpg", ".jpeg", ".png", ".gif", ".webp"]

        if file_extension not in allowed_extensions:
            raise UploadValidationError(
                detail=f"不支持的图片格式，仅支持: {', '.join(allowed_extensions)}",
            )

        file_content = await file.read()

        max_size = 10 * 1024 * 1024  # 10MB
        if len(file_content) > max_size:
            raise UploadValidationError(detail=f"文件大小超出限制，最大允许10MB")

        return file_content

    async def check_file(self, file: UploadFile) -> bytes:
        """
        Validate a generic uploaded file.

        Raises:
            UploadValidationError: Raised when the file is invalid.
        """
        file_content = await file.read()

        max_size = 10 * 1024 * 1024  # 10MB
        if len(file_content) > max_size:
            raise UploadValidationError(detail=f"文件大小超出限制，最大允许10MB")

        return file_content

    async def upload_to_oss(self, file_content: bytes, oss_file_name: str, file_type: str = "common") -> str:
        """
        Store a file via the backend matching the configured provider.

        Historical entry name kept for compatibility; dispatches to the local
        backend when object storage is not enabled.

        Raises:
            UploadOperationError: Raised when the backend operation fails.
        """
        storage_settings = await self.get_storage_settings()
        backend = self._select_backend(storage_settings)
        return await backend.put(file_content, oss_file_name, file_type, storage_settings)

    async def upload_image(self, file: UploadFile) -> Dict:
        """
        Upload a single image via the configured storage backend.

        Raises:
            UploadValidationError: Raised when the file is invalid.
        """
        file_content = await self.check_image_file(file)
        file_name = self.generate_oss_file_name(file.filename)
        file_url = await self.upload_to_oss(file_content, file_name, file_type="image")

        return {"url": file_url, "name": file.filename, "size": len(file_content)}

    async def upload_avatar(self, file: UploadFile) -> Dict:
        """
        Upload an avatar image and normalize it to WebP before storing it.

        Raises:
            UploadValidationError: Raised when the file is invalid.
        """
        file_content = await self.check_image_file(file)
        webp_content = self.convert_avatar_to_webp(file_content)
        file_name = self.generate_oss_file_name(file.filename, extension_override=".webp")
        file_url = await self.upload_to_oss(webp_content, file_name, file_type="avatar")

        return {"url": file_url, "name": file_name, "size": len(webp_content)}

    async def upload_files(self, files: List[UploadFile]) -> List[Dict]:
        """
        Upload multiple files via the configured storage backend.

        Raises:
            UploadValidationError: Raised when the batch is invalid.
        """
        if not files:
            raise UploadValidationError(detail="没有提供要上传的文件")

        max_files = 10
        if len(files) > max_files:
            raise UploadValidationError(detail=f"一次最多上传{max_files}个文件")

        result = []

        for file in files:
            file_content = await self.check_file(file)
            file_name = self.generate_oss_file_name(file.filename)

            file_extension = self.get_file_extension(file.filename).lower()
            file_type = "common"

            if file_extension in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
                file_type = "image"
            elif file_extension in [".doc", ".docx", ".pdf", ".txt", ".xls", ".xlsx"]:
                file_type = "document"
            elif file_extension in [".mp4", ".avi", ".mov", ".wmv"]:
                file_type = "video"

            file_url = await self.upload_to_oss(file_content, file_name, file_type=file_type)

            result.append({"url": file_url, "name": file.filename, "size": len(file_content)})

        return result

    async def list_files(self, prefix: str | None = None, max_keys: int = 100) -> List[Dict]:
        """
        Return the file list from the configured storage backend.

        Raises:
            UploadOperationError: Raised when the listing fails.
        """
        storage_settings = await self.get_storage_settings()
        backend = self._select_backend(storage_settings)
        return await backend.list(prefix, max_keys, storage_settings)

    async def delete_file(self, file_key: str) -> bool:
        """
        Delete a file from the backend matching its key shape.

        Raises:
            UploadOperationError: Raised when the deletion fails.
        """
        storage_settings = await self.get_storage_settings()
        if not self.is_object_storage_enabled(storage_settings) or self.is_local_file_key(file_key, storage_settings):
            return await self.local_backend.delete(file_key, storage_settings)
        return await self.oss_backend.delete(file_key, storage_settings)

    async def set_public_acl(self, prefix: str | None, *, actor: User) -> Dict:
        """Set public-read ACL after verifying the actor is a superuser."""
        if not actor.is_superuser:
            raise AuthorizationError(detail="只有管理员才能执行此操作")
        return await self.set_object_public_acl(prefix)

    async def set_object_public_acl(self, prefix: str | None = None) -> Dict:
        """
        Set public-read ACL on files under the given prefix.

        Raises:
            UploadOperationError: Raised when the batch operation fails.
        """
        storage_settings = await self.get_storage_settings()
        backend = self._select_backend(storage_settings)
        return await backend.set_public_acl(prefix, storage_settings)
