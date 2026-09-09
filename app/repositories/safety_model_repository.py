from app.models import SafetyModel
from app.repositories.base import BaseRepository

from app.schemas.safety import SafetyModelCreate, SafetyModelUpdate


class SafetyModelRepository(BaseRepository[SafetyModel, SafetyModelCreate, SafetyModelUpdate]):
    def __init__(self) -> None:
        super().__init__(SafetyModel)

    async def list_by_user(self, user_id: int) -> list[SafetyModel]:
        return list(await SafetyModel.filter(user_id=user_id).order_by("-created_at"))

    async def get_for_user(self, model_id: int, user_id: int) -> SafetyModel | None:
        return await SafetyModel.get_or_none(id=model_id, user_id=user_id)
