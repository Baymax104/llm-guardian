import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.core.container import Container

container = Container()
from app.core.exceptions import RecordAlreadyExistsError, RecordNotFoundError, ValidationError
from app.models.enums import AiIntensity, PatternPreset, RuleTarget, SafetyRuleType, ViolateOn, WordMatchMode
from app.schemas.safety import (
    ApiKeyCreate,
    ProxyCreate,
    ProxyStatusUpdate,
    ProxyUpdate,
    SafetyModelCreate,
    SafetyModelUpdate,
    SafetyRuleCreate,
    SafetyRuleUpdate,
)
from app.services.api_key_service import generate_api_key, mask_api_key

proxy_admin_service = container.proxy_admin_service()
safety_rule_service = container.safety_rule_service()
safety_model_service = container.safety_model_service()
api_key_service = container.api_key_service()

user = SimpleNamespace(id=1, is_active=True)
other_user = SimpleNamespace(id=2, is_active=True)


def make_proxy(**overrides):
    base = {"id": 1, "name": "p", "slug": "gpt-4o", "enabled": True, "user_id": 1}
    base.update(overrides)
    return SimpleNamespace(**base)


def make_rule(**overrides):
    base = {
        "id": 1,
        "name": "词表",
        "rule_type": SafetyRuleType.WORD_LIST.value,
        "target": RuleTarget.INPUT.value,
        "enabled": True,
        "config": {"words": ["机密"], "match_mode": WordMatchMode.ANY.value, "violate_on": ViolateOn.HIT.value},
    }
    base.update(overrides)
    return SimpleNamespace(**base)


class ProxyAdminServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_create_rejects_duplicate_slug(self) -> None:
        with patch.object(proxy_admin_service.proxy_repository, "slug_taken", new=AsyncMock(return_value=True)):
            with self.assertRaisesRegex(RecordAlreadyExistsError, "调用标识已被使用"):
                await proxy_admin_service.create_proxy(
                    ProxyCreate(
                        name="p", slug="gpt-4o", provider="openai",
                        base_url="https://api.openai.com/v1", upstream_model="gpt-4o",
                        upstream_api_key="sk-x",
                    ),
                    user=user,
                )

    async def test_create_requires_api_key(self) -> None:
        with patch.object(proxy_admin_service.proxy_repository, "slug_taken", new=AsyncMock(return_value=False)):
            with self.assertRaisesRegex(ValidationError, "API Key"):
                await proxy_admin_service.create_proxy(
                    ProxyCreate(
                        name="p", slug="gpt-4o", provider="openai",
                        base_url="https://api.openai.com/v1", upstream_model="gpt-4o",
                        upstream_api_key="",
                    ),
                    user=user,
                )

    async def test_update_blank_key_keeps_old(self) -> None:
        captured = {}

        async def fake_update(record_id, data):
            captured.update(data)
            return make_proxy()

        with patch.object(proxy_admin_service.proxy_repository, "get_for_user", new=AsyncMock(return_value=make_proxy())), \
             patch.object(proxy_admin_service.proxy_repository, "slug_taken", new=AsyncMock(return_value=False)), \
             patch.object(proxy_admin_service.proxy_repository, "update", new=AsyncMock(side_effect=fake_update)):
            await proxy_admin_service.update_proxy(
                ProxyUpdate(
                    id=1, name="p", slug="new-slug", provider="openai",
                    base_url="https://api.openai.com/v1", upstream_model="gpt-4o",
                    upstream_api_key="",
                ),
                user=user,
            )
        self.assertNotIn("upstream_api_key", captured)

    async def test_update_with_key_includes_it(self) -> None:
        captured = {}

        async def fake_update(record_id, data):
            captured.update(data)

        with patch.object(proxy_admin_service.proxy_repository, "get_for_user", new=AsyncMock(return_value=make_proxy())), \
             patch.object(proxy_admin_service.proxy_repository, "slug_taken", new=AsyncMock(return_value=False)), \
             patch.object(proxy_admin_service.proxy_repository, "update", new=AsyncMock(side_effect=fake_update)):
            await proxy_admin_service.update_proxy(
                ProxyUpdate(
                    id=1, name="p", slug="gpt-4o", provider="openai",
                    base_url="https://api.openai.com/v1", upstream_model="gpt-4o",
                    upstream_api_key="sk-new",
                ),
                user=user,
            )
        self.assertEqual(captured["upstream_api_key"], "sk-new")

    async def test_update_missing_proxy_404(self) -> None:
        with patch.object(proxy_admin_service.proxy_repository, "get_for_user", new=AsyncMock(return_value=None)):
            with self.assertRaisesRegex(RecordNotFoundError, "代理不存在"):
                await proxy_admin_service.update_proxy(
                    ProxyUpdate(
                        id=9, name="p", slug="s", provider="openai",
                        base_url="https://x", upstream_model="m", upstream_api_key="k",
                    ),
                    user=user,
                )

    async def test_delete_cascades_bindings(self) -> None:
        clear_mock = AsyncMock()
        remove_mock = AsyncMock()
        with patch.object(proxy_admin_service.proxy_repository, "get_for_user", new=AsyncMock(return_value=make_proxy())), \
             patch.object(proxy_admin_service.proxy_repository, "clear_rule_bindings", clear_mock), \
             patch.object(proxy_admin_service.proxy_repository, "remove", remove_mock):
            await proxy_admin_service.delete_proxy(1, user=user)
        clear_mock.assert_awaited_once_with(1)
        remove_mock.assert_awaited_once_with(1)

    async def test_bindings_reject_foreign_rule(self) -> None:
        with patch.object(proxy_admin_service.proxy_repository, "get_for_user", new=AsyncMock(return_value=make_proxy())), \
             patch.object(proxy_admin_service.safety_rule_repository, "get_for_user", new=AsyncMock(return_value=None)):
            with self.assertRaisesRegex(ValidationError, "规则不存在"):
                await proxy_admin_service.update_proxy_bindings(1, [5], user=user)

    async def test_bindings_replace(self) -> None:
        replace_mock = AsyncMock()
        with patch.object(proxy_admin_service.proxy_repository, "get_for_user", new=AsyncMock(return_value=make_proxy())), \
             patch.object(proxy_admin_service.safety_rule_repository, "get_for_user", new=AsyncMock(return_value=make_rule())), \
             patch.object(proxy_admin_service.proxy_repository, "replace_rule_bindings", replace_mock):
            await proxy_admin_service.update_proxy_bindings(1, [1, 2, 2], user=user)
        replace_mock.assert_awaited_once_with(1, [1, 2, 2])


class SafetyRuleServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_create_rejects_duplicate_name(self) -> None:
        payload = SafetyRuleCreate(
            name="重名", rule_type=SafetyRuleType.WORD_LIST.value, target=RuleTarget.INPUT.value,
            enabled=True, config={"words": ["a"], "match_mode": "any", "violate_on": "hit"},
        )
        with patch.object(safety_rule_service.safety_rule_repository, "name_taken", new=AsyncMock(return_value=True)):
            with self.assertRaisesRegex(RecordAlreadyExistsError, "规则名称已被使用"):
                await safety_rule_service.create_rule(payload, user=user)

    async def test_create_rejects_mismatched_config(self) -> None:
        payload = SafetyRuleCreate(
            name="坏配置", rule_type=SafetyRuleType.LENGTH.value, target=RuleTarget.OUTPUT.value,
            enabled=True, config={"max_length": "not-number", "violate_on": "hit"},
        )
        with patch.object(safety_rule_service.safety_rule_repository, "name_taken", new=AsyncMock(return_value=False)):
            with self.assertRaisesRegex(ValidationError, "规则配置无效"):
                await safety_rule_service.create_rule(payload, user=user)

    async def test_json_rule_accepts_valid_schema(self) -> None:
        schema = {"type": "object", "properties": {"a": {"type": "number"}}, "required": ["a"]}
        payload = SafetyRuleCreate(
            name="结构校验", rule_type=SafetyRuleType.JSON.value, target=RuleTarget.INPUT.value,
            enabled=True, config={"violate_on": "hit", "schema": schema},
        )
        captured: dict = {}

        async def fake_create(data: dict) -> dict:
            captured.update(data)
            return data

        with patch.object(safety_rule_service.safety_rule_repository, "name_taken", new=AsyncMock(return_value=False)), \
                patch.object(safety_rule_service.safety_rule_repository, "create", new=AsyncMock(side_effect=fake_create)):
            await safety_rule_service.create_rule(payload, user=user)
        self.assertEqual(captured["config"]["schema"], schema)

    async def test_json_rule_rejects_invalid_schema(self) -> None:
        payload = SafetyRuleCreate(
            name="坏Schema", rule_type=SafetyRuleType.JSON.value, target=RuleTarget.INPUT.value,
            enabled=True, config={"violate_on": "hit", "schema": {"type": "object", "required": "a"}},
        )
        with patch.object(safety_rule_service.safety_rule_repository, "name_taken", new=AsyncMock(return_value=False)):
            with self.assertRaisesRegex(ValidationError, r"规则配置无效\(schema\)"):
                await safety_rule_service.create_rule(payload, user=user)

    async def test_json_rule_normalizes_empty_schema_to_none(self) -> None:
        payload = SafetyRuleCreate(
            name="格式校验", rule_type=SafetyRuleType.JSON.value, target=RuleTarget.INPUT.value,
            enabled=True, config={"violate_on": "hit", "schema": {}},
        )
        captured: dict = {}

        async def fake_create(data: dict) -> dict:
            captured.update(data)
            return data

        with patch.object(safety_rule_service.safety_rule_repository, "name_taken", new=AsyncMock(return_value=False)), \
                patch.object(safety_rule_service.safety_rule_repository, "create", new=AsyncMock(side_effect=fake_create)):
            await safety_rule_service.create_rule(payload, user=user)
        self.assertIsNone(captured["config"]["schema"])

    async def test_ai_rule_requires_owned_model(self) -> None:
        payload = SafetyRuleCreate(
            name="AI", rule_type=SafetyRuleType.AI.value, target=RuleTarget.INPUT.value,
            enabled=True,
            config={"model_id": 3, "intensity": AiIntensity.STANDARD.value, "prompt": "审核"},
        )
        with patch.object(safety_rule_service.safety_rule_repository, "name_taken", new=AsyncMock(return_value=False)), \
             patch.object(safety_rule_service.safety_model_repository, "get_for_user", new=AsyncMock(return_value=None)):
            with self.assertRaisesRegex(ValidationError, "安全模型"):
                await safety_rule_service.create_rule(payload, user=user)

    async def test_pattern_custom_invalid_regex_rejected(self) -> None:
        payload = SafetyRuleCreate(
            name="坏正则", rule_type=SafetyRuleType.PATTERN.value, target=RuleTarget.INPUT.value,
            enabled=True, config={"source": "custom", "regex": "([unclosed", "violate_on": "hit"},
        )
        with patch.object(safety_rule_service.safety_rule_repository, "name_taken", new=AsyncMock(return_value=False)):
            with self.assertRaisesRegex(ValidationError, "正则"):
                await safety_rule_service.create_rule(payload, user=user)

    async def test_create_valid_word_list(self) -> None:
        create_mock = AsyncMock()
        payload = SafetyRuleCreate(
            name="词表", rule_type=SafetyRuleType.WORD_LIST.value, target=RuleTarget.INPUT.value,
            enabled=True,
            config={"words": [" 机密 ", ""], "match_mode": WordMatchMode.ALL.value, "violate_on": ViolateOn.HIT.value},
        )
        with patch.object(safety_rule_service.safety_rule_repository, "name_taken", new=AsyncMock(return_value=False)), \
             patch.object(safety_rule_service.safety_rule_repository, "create", create_mock):
            await safety_rule_service.create_rule(payload, user=user)
        create_mock.assert_awaited_once()
        saved = create_mock.await_args.args[0]
        self.assertEqual(saved["config"]["words"], ["机密"])  # 去空白规范化

    async def test_delete_rule_clears_bindings(self) -> None:
        clear_mock = AsyncMock()
        remove_mock = AsyncMock()
        with patch.object(safety_rule_service.safety_rule_repository, "get_for_user", new=AsyncMock(return_value=make_rule())), \
             patch.object(safety_rule_service.proxy_repository, "remove_rule_bindings_for_rule", clear_mock), \
             patch.object(safety_rule_service.safety_rule_repository, "remove", remove_mock):
            await safety_rule_service.delete_rule(1, user=user)
        clear_mock.assert_awaited_once_with(1)
        remove_mock.assert_awaited_once_with(1)


class SafetyModelServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def make_model(self):
        return SimpleNamespace(id=1, name="m", provider="openai", base_url="https://x", model="gpt", api_key="k", user_id=1)

    async def test_delete_rejected_when_referenced(self) -> None:
        with patch.object(safety_model_service.safety_model_repository, "get_for_user", new=AsyncMock(return_value=self.make_model())), \
             patch.object(safety_model_service.safety_rule_repository, "count_model_usage", new=AsyncMock(return_value=2)):
            with self.assertRaisesRegex(RecordAlreadyExistsError, "仍被 2 条 AI 规则使用"):
                await safety_model_service.delete_model(1, user=user)

    async def test_delete_allowed_when_not_referenced(self) -> None:
        remove_mock = AsyncMock()
        with patch.object(safety_model_service.safety_model_repository, "get_for_user", new=AsyncMock(return_value=self.make_model())), \
             patch.object(safety_model_service.safety_rule_repository, "count_model_usage", new=AsyncMock(return_value=0)), \
             patch.object(safety_model_service.safety_model_repository, "remove", remove_mock):
            await safety_model_service.delete_model(1, user=user)
        remove_mock.assert_awaited_once_with(1)

    async def test_update_blank_key_keeps_old(self) -> None:
        captured = {}

        async def fake_update(record_id, data):
            captured.update(data)

        with patch.object(safety_model_service.safety_model_repository, "get_for_user", new=AsyncMock(return_value=self.make_model())), \
             patch.object(safety_model_service.safety_model_repository, "update", new=AsyncMock(side_effect=fake_update)):
            await safety_model_service.update_model(
                SafetyModelUpdate(id=1, name="m2", provider="openai", base_url="https://x", model="gpt", api_key=""),
                user=user,
            )
        self.assertNotIn("api_key", captured)
        self.assertEqual(captured["name"], "m2")


class ApiKeyServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_key_format(self) -> None:
        key = generate_api_key()
        self.assertTrue(key.startswith("lg-"))
        self.assertEqual(len(key), 3 + 48)
        int(key[3:], 16)  # 48 位十六进制

    def test_mask_format(self) -> None:
        key = "lg-8f3da51c92e47b06d1a4f7c8e2b90d35a71f6c0d48e9b2a7"
        self.assertEqual(mask_api_key(key), "lg-8f3…b2a7")

    async def test_create_returns_plaintext_once(self) -> None:
        created = {}

        async def fake_create(payload):
            created.update(payload)
            return SimpleNamespace(id=7, name=payload["name"], masked_key=payload["masked_key"],
                                   created_at=__import__("datetime").datetime(2026, 9, 9, 10, 0, 0))

        with patch.object(api_key_service.api_key_repository, "create", new=AsyncMock(side_effect=fake_create)):
            result = await api_key_service.create_api_key(ApiKeyCreate(name="生产"), user=user)
        self.assertTrue(result["key"].startswith("lg-"))
        self.assertEqual(result["masked_key"], mask_api_key(result["key"]))
        self.assertEqual(result["created_at"], "2026-09-09 10:00:00")

    async def test_delete_scoped_to_user(self) -> None:
        remove_mock = AsyncMock()
        item = SimpleNamespace(id=3)
        with patch.object(api_key_service.api_key_repository, "get_for_user", new=AsyncMock(return_value=item)), \
             patch.object(api_key_service.api_key_repository, "remove", remove_mock):
            await api_key_service.delete_api_key(3, user=other_user)
        remove_mock.assert_awaited_once_with(3)


if __name__ == "__main__":
    unittest.main()
