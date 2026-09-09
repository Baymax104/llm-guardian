"""安全模型管理服务：CRUD、被 AI 规则引用时删除保护（用户隔离）。"""

from __future__ import annotations

from app.core.exceptions import RecordAlreadyExistsError, RecordNotFoundError, ValidationError
from app.models import User
from app.repositories.safety_model_repository import SafetyModelRepository
from app.repositories.safety_rule_repository import SafetyRuleRepository
from app.schemas.safety import SafetyModelCreate, SafetyModelUpdate

SAFETY_MODEL_RESPONSE_EXCLUDED_FIELDS = ["api_key"]


class SafetyModelService:
    def __init__(
        self,
        safety_model_repository: SafetyModelRepository,
        safety_rule_repository: SafetyRuleRepository,
    ) -> None:
        self.safety_model_repository = safety_model_repository
        self.safety_rule_repository = safety_rule_repository

    async def list_models(self, user: User) -> list[dict]:
        models = await self.safety_model_repository.list_by_user(user.id)
        result = []
        for model in models:
            item = await model.to_dict(exclude_fields=SAFETY_MODEL_RESPONSE_EXCLUDED_FIELDS)
            item["usage_count"] = await self.safety_rule_repository.count_model_usage(model.id)
            result.append(item)
        return result

    async def create_model(self, payload: SafetyModelCreate, *, user: User) -> None:
        if not payload.api_key:
            raise ValidationError("API Key 不能为空")
        await self.safety_model_repository.create({**payload.create_dict(), "user_id": user.id})

    async def update_model(self, payload: SafetyModelUpdate, *, user: User) -> None:
        target = await self.safety_model_repository.get_for_user(payload.id, user.id)
        if not target:
            raise RecordNotFoundError("安全模型不存在")

        update_data = payload.model_dump(exclude={"id", "api_key"})
        # 密钥留空表示保持不变
        if payload.api_key:
            update_data["api_key"] = payload.api_key
        await self.safety_model_repository.update(payload.id, update_data)

    async def delete_model(self, model_id: int, *, user: User) -> None:
        target = await self.safety_model_repository.get_for_user(model_id, user.id)
        if not target:
            raise RecordNotFoundError("安全模型不存在")

        usage = await self.safety_rule_repository.count_model_usage(model_id)
        if usage > 0:
            raise RecordAlreadyExistsError(f"该安全模型仍被 {usage} 条 AI 规则使用")

        await self.safety_model_repository.remove(model_id)
