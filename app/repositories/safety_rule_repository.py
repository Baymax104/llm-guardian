from app.models import SafetyRule
from app.repositories.base import BaseRepository

from app.schemas.safety import SafetyRuleCreate, SafetyRuleUpdate


class SafetyRuleRepository(BaseRepository[SafetyRule, SafetyRuleCreate, SafetyRuleUpdate]):
    def __init__(self) -> None:
        super().__init__(SafetyRule)

    async def list_by_user(self, user_id: int) -> list[SafetyRule]:
        return list(await SafetyRule.filter(user_id=user_id).order_by("-created_at"))

    async def get_for_user(self, rule_id: int, user_id: int) -> SafetyRule | None:
        return await SafetyRule.get_or_none(id=rule_id, user_id=user_id)

    async def name_taken(self, user_id: int, name: str, *, exclude_id: int | None = None) -> bool:
        query = SafetyRule.filter(user_id=user_id, name=name)
        if exclude_id is not None:
            query = query.exclude(id=exclude_id)
        return await query.exists()

    async def count_model_usage(self, model_id: int) -> int:
        # SQLite 下 Tortoise 不支持 JSONField 路径过滤（config__model_id），改为取全部 AI 规则后在应用侧匹配
        rules = await SafetyRule.filter(rule_type="ai")
        return sum(1 for rule in rules if (rule.config or {}).get("model_id") == model_id)
