from app.models import ApiKey
from app.repositories.base import BaseRepository

from app.schemas.safety import ApiKeyCreate


class ApiKeyRepository(BaseRepository[ApiKey, ApiKeyCreate, ApiKeyCreate]):
    def __init__(self) -> None:
        super().__init__(ApiKey)

    async def list_by_user(self, user_id: int) -> list[ApiKey]:
        return list(await ApiKey.filter(user_id=user_id).order_by("-created_at"))

    async def get_for_user(self, key_id: int, user_id: int) -> ApiKey | None:
        return await ApiKey.get_or_none(id=key_id, user_id=user_id)

    async def get_by_key(self, key: str) -> ApiKey | None:
        return await ApiKey.get_or_none(key=key)
