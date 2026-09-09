from app.models import Proxy, ProxyRule, SafetyRule
from app.repositories.base import BaseRepository

from app.schemas.safety import ProxyCreate, ProxyUpdate


class ProxyRepository(BaseRepository[Proxy, ProxyCreate, ProxyUpdate]):
    def __init__(self) -> None:
        super().__init__(Proxy)

    async def list_by_user(self, user_id: int) -> list[Proxy]:
        return list(await Proxy.filter(user_id=user_id).order_by("-created_at"))

    async def get_for_user(self, proxy_id: int, user_id: int) -> Proxy | None:
        return await Proxy.get_or_none(id=proxy_id, user_id=user_id)

    async def get_by_slug_for_user(self, user_id: int, slug: str) -> Proxy | None:
        return await Proxy.get_or_none(user_id=user_id, slug=slug)

    async def slug_taken(self, user_id: int, slug: str, *, exclude_id: int | None = None) -> bool:
        query = Proxy.filter(user_id=user_id, slug=slug)
        if exclude_id is not None:
            query = query.exclude(id=exclude_id)
        return await query.exists()

    async def count_rules(self, proxy_id: int) -> int:
        return await ProxyRule.filter(proxy_id=proxy_id).count()

    async def count_rules_bulk(self, proxy_ids: list[int]) -> dict[int, int]:
        bindings = await ProxyRule.filter(proxy_id__in=proxy_ids).values_list("proxy_id", flat=True)
        counter: dict[int, int] = {}
        for proxy_id in bindings:
            counter[proxy_id] = counter.get(proxy_id, 0) + 1
        return counter

    async def list_rule_ids(self, proxy_id: int) -> list[int]:
        rows = await ProxyRule.filter(proxy_id=proxy_id).values_list("rule_id", flat=True)
        return list(rows)

    async def replace_rule_bindings(self, proxy_id: int, rule_ids: list[int]) -> None:
        await ProxyRule.filter(proxy_id=proxy_id).delete()
        if rule_ids:
            await ProxyRule.bulk_create([ProxyRule(proxy_id=proxy_id, rule_id=rid) for rid in dict.fromkeys(rule_ids)])

    async def remove_rule_bindings_for_rule(self, rule_id: int) -> None:
        await ProxyRule.filter(rule_id=rule_id).delete()

    async def count_rule_bindings_for_rule(self, rule_id: int) -> int:
        return await ProxyRule.filter(rule_id=rule_id).count()

    async def clear_rule_bindings(self, proxy_id: int) -> None:
        await ProxyRule.filter(proxy_id=proxy_id).delete()

    async def list_enabled_rules_for_proxy(self, proxy_id: int) -> list[SafetyRule]:
        """加载代理绑定的启用规则（含规则本体）。"""
        bindings = await ProxyRule.filter(proxy_id=proxy_id).values_list("rule_id", flat=True)
        if not bindings:
            return []
        return list(await SafetyRule.filter(id__in=list(bindings), enabled=True))
