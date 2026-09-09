"""模型代理管理服务：CRUD、启停、规则绑定（用户隔离）。"""

from __future__ import annotations

from app.core.exceptions import RecordAlreadyExistsError, RecordNotFoundError, ValidationError
from app.models import Proxy, User
from app.repositories.proxy_repository import ProxyRepository
from app.repositories.safety_rule_repository import SafetyRuleRepository
from app.schemas.safety import ProxyCreate, ProxyUpdate

PROXY_RESPONSE_EXCLUDED_FIELDS = ["upstream_api_key"]


class ProxyAdminService:
    def __init__(self, proxy_repository: ProxyRepository, safety_rule_repository: SafetyRuleRepository) -> None:
        self.proxy_repository = proxy_repository
        self.safety_rule_repository = safety_rule_repository

    async def list_proxies(self, user: User) -> list[dict]:
        proxies = await self.proxy_repository.list_by_user(user.id)
        counter = await self.proxy_repository.count_rules_bulk([proxy.id for proxy in proxies])
        result = []
        for proxy in proxies:
            item = await proxy.to_dict(exclude_fields=PROXY_RESPONSE_EXCLUDED_FIELDS)
            item["rule_count"] = counter.get(proxy.id, 0)
            result.append(item)
        return result

    async def create_proxy(self, payload: ProxyCreate, *, user: User) -> None:
        if await self.proxy_repository.slug_taken(user.id, payload.slug):
            raise RecordAlreadyExistsError("调用标识已被使用，请更换")
        if not payload.upstream_api_key:
            raise ValidationError("上游 API Key 不能为空")
        await self.proxy_repository.create({**payload.create_dict(), "user_id": user.id})

    async def update_proxy(self, payload: ProxyUpdate, *, user: User) -> None:
        target = await self.proxy_repository.get_for_user(payload.id, user.id)
        if not target:
            raise RecordNotFoundError("代理不存在")
        if await self.proxy_repository.slug_taken(user.id, payload.slug, exclude_id=payload.id):
            raise RecordAlreadyExistsError("调用标识已被使用，请更换")

        update_data = payload.model_dump(exclude={"id", "upstream_api_key"})
        # 密钥留空表示保持不变
        if payload.upstream_api_key:
            update_data["upstream_api_key"] = payload.upstream_api_key
        await self.proxy_repository.update(payload.id, update_data)

    async def update_proxy_status(self, proxy_id: int, enabled: bool, *, user: User) -> None:
        target = await self.proxy_repository.get_for_user(proxy_id, user.id)
        if not target:
            raise RecordNotFoundError("代理不存在")
        target.enabled = enabled
        await target.save(update_fields=["enabled", "updated_at"])

    async def delete_proxy(self, proxy_id: int, *, user: User) -> None:
        target = await self.proxy_repository.get_for_user(proxy_id, user.id)
        if not target:
            raise RecordNotFoundError("代理不存在")
        await self.proxy_repository.clear_rule_bindings(proxy_id)
        await self.proxy_repository.remove(proxy_id)

    async def get_proxy_bindings(self, proxy_id: int, *, user: User) -> dict:
        target = await self.proxy_repository.get_for_user(proxy_id, user.id)
        if not target:
            raise RecordNotFoundError("代理不存在")
        return {"rule_ids": await self.proxy_repository.list_rule_ids(proxy_id)}

    async def update_proxy_bindings(self, proxy_id: int, rule_ids: list[int], *, user: User) -> None:
        target = await self.proxy_repository.get_for_user(proxy_id, user.id)
        if not target:
            raise RecordNotFoundError("代理不存在")

        # 仅允许绑定属于当前用户的规则
        for rule_id in dict.fromkeys(rule_ids):
            rule = await self.safety_rule_repository.get_for_user(rule_id, user.id)
            if not rule:
                raise ValidationError(f"规则不存在或不属于当前用户: {rule_id}")

        await self.proxy_repository.replace_rule_bindings(proxy_id, rule_ids)
