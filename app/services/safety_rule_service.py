"""安全规则管理服务：CRUD、启停、config 判别校验（用户隔离）。"""

from __future__ import annotations

from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import RecordAlreadyExistsError, RecordNotFoundError, ValidationError
from app.models import SafetyRule, User
from app.repositories.proxy_repository import ProxyRepository
from app.repositories.safety_model_repository import SafetyModelRepository
from app.repositories.safety_rule_repository import SafetyRuleRepository
from app.schemas.safety import (
    AiConfig,
    JsonConfig,
    LengthConfig,
    PatternCustomConfig,
    PatternPredefinedConfig,
    SafetyRuleCreate,
    SafetyRuleUpdate,
)

# rule_type → config 判别校验模型
RULE_CONFIG_MODELS = {
    "word_list": dict,
    "pattern": None,  # 由 source 二次判别，见 _validate_config
    "length": LengthConfig,
    "json": JsonConfig,
    "ai": AiConfig,
}

VALID_RULE_TYPES = {"word_list", "pattern", "length", "json", "ai"}
VALID_TARGETS = {"input", "output"}


def _validate_config(rule_type: str, config: dict) -> dict:
    """按 rule_type 判别校验 config 结构，返回规范化后的 config dict。"""
    if not isinstance(config, dict):
        raise ValidationError("规则配置必须为对象")

    if rule_type == "word_list":
        from app.schemas.safety import WordListConfig

        model_cls: type = WordListConfig
    elif rule_type == "pattern":
        source = config.get("source")
        model_cls = PatternCustomConfig if source == "custom" else PatternPredefinedConfig
    else:
        model_cls = RULE_CONFIG_MODELS.get(rule_type)  # type: ignore[assignment]

    if model_cls is None:
        raise ValidationError(f"不支持的规则类型: {rule_type}")

    try:
        validated = model_cls.model_validate(config)
    except PydanticValidationError as exc:
        errors = exc.errors()
        message = errors[0].get("msg") if errors else "规则配置校验失败"
        loc = errors[0].get("loc") if errors else ()
        raise ValidationError(f"规则配置无效({':'.join(str(x) for x in loc)}): {message}") from exc

    return validated.model_dump()


class SafetyRuleService:
    def __init__(
        self,
        safety_rule_repository: SafetyRuleRepository,
        safety_model_repository: SafetyModelRepository,
        proxy_repository: ProxyRepository,
    ) -> None:
        self.safety_rule_repository = safety_rule_repository
        self.safety_model_repository = safety_model_repository
        self.proxy_repository = proxy_repository

    async def list_rules(self, user: User) -> list[dict]:
        rules = await self.safety_rule_repository.list_by_user(user.id)
        # usage_count：被多少代理绑定
        usage_counter: dict[int, int] = {}
        for rule in rules:
            count = await self.proxy_repository.count_rule_bindings_for_rule(rule.id)
            usage_counter[rule.id] = count
        result = []
        for rule in rules:
            item = await rule.to_dict()
            item["usage_count"] = usage_counter.get(rule.id, 0)
            result.append(item)
        return result

    async def _validate_payload(self, payload: SafetyRuleCreate, *, user: User, exclude_id: int | None = None) -> dict:
        if payload.rule_type not in VALID_RULE_TYPES:
            raise ValidationError(f"不支持的规则类型: {payload.rule_type}")
        if payload.target not in VALID_TARGETS:
            raise ValidationError(f"不支持的判定对象: {payload.target}")
        if await self.safety_rule_repository.name_taken(user.id, payload.name, exclude_id=exclude_id):
            raise RecordAlreadyExistsError("规则名称已被使用，请更换")

        config = _validate_config(payload.rule_type, payload.config)

        # AI 规则：安全模型必须属于当前用户
        if payload.rule_type == "ai":
            model = await self.safety_model_repository.get_for_user(config["model_id"], user.id)
            if not model:
                raise ValidationError("安全模型不存在或不属于当前用户")

        return config

    async def create_rule(self, payload: SafetyRuleCreate, *, user: User) -> None:
        config = await self._validate_payload(payload, user=user)
        await self.safety_rule_repository.create(
            {
                "name": payload.name,
                "rule_type": payload.rule_type,
                "target": payload.target,
                "enabled": payload.enabled,
                "config": config,
                "user_id": user.id,
            }
        )

    async def update_rule(self, payload: SafetyRuleUpdate, *, user: User) -> None:
        target = await self.safety_rule_repository.get_for_user(payload.id, user.id)
        if not target:
            raise RecordNotFoundError("规则不存在")
        config = await self._validate_payload(payload, user=user, exclude_id=payload.id)
        await self.safety_rule_repository.update(
            payload.id,
            {
                "name": payload.name,
                "rule_type": payload.rule_type,
                "target": payload.target,
                "enabled": payload.enabled,
                "config": config,
            },
        )

    async def update_rule_status(self, rule_id: int, enabled: bool, *, user: User) -> None:
        target = await self.safety_rule_repository.get_for_user(rule_id, user.id)
        if not target:
            raise RecordNotFoundError("规则不存在")
        target.enabled = enabled
        await target.save(update_fields=["enabled", "updated_at"])

    async def delete_rule(self, rule_id: int, *, user: User) -> None:
        target = await self.safety_rule_repository.get_for_user(rule_id, user.id)
        if not target:
            raise RecordNotFoundError("规则不存在")
        await self.proxy_repository.remove_rule_bindings_for_rule(rule_id)
        await self.safety_rule_repository.remove(rule_id)
