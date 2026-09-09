"""API Key 管理服务：创建（明文一次性返回）、列表（掩码）、删除。"""

from __future__ import annotations

import secrets

from app.core.exceptions import RecordNotFoundError
from app.models import ApiKey, User
from app.repositories.api_key_repository import ApiKeyRepository
from app.schemas.safety import ApiKeyCreate
from app.settings import settings

API_KEY_PREFIX = "lg-"
API_KEY_BODY_LENGTH = 48


def generate_api_key() -> str:
    """生成 `lg-` 前缀 + 48 位小写十六进制密钥。"""
    return f"{API_KEY_PREFIX}{secrets.token_hex(API_KEY_BODY_LENGTH // 2)}"


def mask_api_key(key: str) -> str:
    """掩码展示：前 6 位 + … + 后 4 位（与前端 mock 契约一致）。"""
    return f"{key[:6]}…{key[-4:]}"


class ApiKeyService:
    def __init__(self, api_key_repository: ApiKeyRepository) -> None:
        self.api_key_repository = api_key_repository

    async def list_api_keys(self, user: User) -> list[dict]:
        keys = await self.api_key_repository.list_by_user(user.id)
        return [
            {"id": item.id, "name": item.name, "masked_key": item.masked_key, "created_at": item.created_at.strftime(settings.DATETIME_FORMAT)}
            for item in keys
        ]

    async def create_api_key(self, payload: ApiKeyCreate, *, user: User) -> dict:
        key = generate_api_key()
        item: ApiKey = await self.api_key_repository.create(
            {
                "name": payload.name,
                "key": key,
                "masked_key": mask_api_key(key),
                "user_id": user.id,
            }
        )
        return {
            "id": item.id,
            "name": item.name,
            "key": key,
            "masked_key": item.masked_key,
            "created_at": item.created_at.strftime(settings.DATETIME_FORMAT),
        }

    async def delete_api_key(self, key_id: int, *, user: User) -> None:
        item = await self.api_key_repository.get_for_user(key_id, user.id)
        if not item:
            raise RecordNotFoundError("密钥不存在")
        await self.api_key_repository.remove(key_id)
