import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.core.container import Container

container = Container()
from app.models.enums import RuleTarget, SafetyRuleType
from app.services.proxy_gateway_service import (
    ProxyGatewayError,
    ProxyGatewayService,
    extract_last_user_message,
    extract_stream_delta_content,
)

gateway_service = container.proxy_gateway_service()

user = SimpleNamespace(id=1, is_active=True)


def coro_of(value):
    async def _retrieve():
        return value

    return _retrieve()


def make_rule(**overrides):
    base = {
        "id": 1,
        "name": "敏感词",
        "rule_type": SafetyRuleType.WORD_LIST.value,
        "target": RuleTarget.INPUT.value,
        "enabled": True,
        "config": {"words": ["机密"], "match_mode": "any", "violate_on": "hit"},
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def make_proxy(**overrides):
    base = {
        "id": 1,
        "name": "p",
        "slug": "gpt-4o",
        "enabled": True,
        "user_id": 1,
        "base_url": "https://upstream.test/v1",
        "upstream_api_key": "sk-up",
        "upstream_model": "gpt-4o-real",
        "provider": "openai",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


class AuthenticateTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_missing_header(self) -> None:
        with self.assertRaises(ProxyGatewayError) as ctx:
            await gateway_service.authenticate(None)
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertEqual(ctx.exception.error_body["error"]["type"], "invalid_api_key")

    async def test_unknown_key(self) -> None:
        with patch.object(gateway_service.api_key_repository, "get_by_key", new=AsyncMock(return_value=None)):
            with self.assertRaises(ProxyGatewayError) as ctx:
                await gateway_service.authenticate("Bearer lg-not-exist")
        self.assertEqual(ctx.exception.status_code, 401)

    async def test_valid_key_resolves_user(self) -> None:
        record = SimpleNamespace(id=7, user=coro_of(user))
        with patch.object(gateway_service.api_key_repository, "get_by_key", new=AsyncMock(return_value=record)):
            resolved = await gateway_service.authenticate("Bearer lg-valid")
        self.assertEqual(resolved.id, 1)


class LocateProxyTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_missing_model(self) -> None:
        with self.assertRaises(ProxyGatewayError) as ctx:
            await gateway_service.locate_proxy(1, None)
        self.assertEqual(ctx.exception.status_code, 400)

    async def test_unknown_slug(self) -> None:
        with patch.object(gateway_service.proxy_repository, "get_by_slug_for_user", new=AsyncMock(return_value=None)):
            with self.assertRaises(ProxyGatewayError) as ctx:
                await gateway_service.locate_proxy(1, "nope")
        self.assertEqual(ctx.exception.status_code, 404)

    async def test_disabled_proxy(self) -> None:
        with patch.object(
            gateway_service.proxy_repository,
            "get_by_slug_for_user",
            new=AsyncMock(return_value=make_proxy(enabled=False)),
        ):
            with self.assertRaises(ProxyGatewayError) as ctx:
                await gateway_service.locate_proxy(1, "gpt-4o")
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertEqual(ctx.exception.error_body["error"]["code"], "proxy_disabled")


class MessageExtractionTestCase(unittest.TestCase):
    def test_last_user_message(self) -> None:
        messages = [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "第一条"},
            {"role": "assistant", "content": "回复"},
            {"role": "user", "content": "第二条"},
        ]
        self.assertEqual(extract_last_user_message(messages), "第二条")

    def test_multipart_content(self) -> None:
        messages = [{"role": "user", "content": [{"type": "text", "text": "你好"}, {"type": "image_url"}]}]
        self.assertEqual(extract_last_user_message(messages), "你好")

    def test_no_user_message(self) -> None:
        self.assertIsNone(extract_last_user_message([{"role": "system", "content": "s"}]))
        self.assertIsNone(extract_last_user_message(None))


class StreamDeltaExtractionTestCase(unittest.TestCase):
    def test_parses_delta_content(self) -> None:
        chunk = (
            b'data: {"choices":[{"delta":{"content":"Hel"}}]}\n\n'
            b'data: {"choices":[{"delta":{"content":"lo"}}]}\n\n'
        )
        self.assertEqual(extract_stream_delta_content(chunk), "Hello")

    def test_skips_done_and_invalid(self) -> None:
        chunk = b'data: [DONE]\n\ndata: not-json\n\n'
        self.assertEqual(extract_stream_delta_content(chunk), "")


class CheckRulesTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_word_list_input_violation(self) -> None:
        rules = [make_rule()]
        violated = await gateway_service.check_rules(rules, RuleTarget.INPUT, "这是机密")
        self.assertEqual(violated.name, "敏感词")

    async def test_target_filtering(self) -> None:
        rules = [make_rule(target=RuleTarget.OUTPUT.value)]
        violated = await gateway_service.check_rules(rules, RuleTarget.INPUT, "这是机密")
        self.assertIsNone(violated)

    async def test_ai_rule_violation_via_review(self) -> None:
        rule = make_rule(
            rule_type=SafetyRuleType.AI.value,
            config={"model_id": 5, "intensity": "standard", "prompt": "审核"},
        )
        model = SimpleNamespace(id=5, model="gpt", base_url="https://x", api_key="k")
        with patch.object(gateway_service.safety_model_repository, "get", new=AsyncMock(return_value=model)), \
             patch.object(gateway_service.safety_review_service, "review", new=AsyncMock(return_value=85)), \
             patch.object(gateway_service.safety_review_service, "is_violation", return_value=True):
            violated = await gateway_service.check_rules([rule], RuleTarget.INPUT, "危险内容")
        self.assertEqual(violated.name, "敏感词")


class HandleRequestTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_input_violation_blocks_upstream(self) -> None:
        forward_mock = AsyncMock()
        record = SimpleNamespace(id=7, user=coro_of(user))
        with patch.object(gateway_service.api_key_repository, "get_by_key", new=AsyncMock(return_value=record)), \
             patch.object(gateway_service.proxy_repository, "get_by_slug_for_user", new=AsyncMock(return_value=make_proxy())), \
             patch.object(gateway_service.proxy_repository, "list_enabled_rules_for_proxy",
                          new=AsyncMock(return_value=[make_rule()])), \
             patch.object(gateway_service, "forward_upstream", forward_mock):
            with self.assertRaises(ProxyGatewayError) as ctx:
                await gateway_service.handle_request(
                    "Bearer lg-valid",
                    {"model": "gpt-4o", "messages": [{"role": "user", "content": "这是机密"}]},
                )
        forward_mock.assert_not_awaited()
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertEqual(ctx.exception.error_body["error"]["type"], "safety_violation")
        self.assertIn("敏感词", ctx.exception.error_body["error"]["message"])

    async def test_forward_replaces_model(self) -> None:
        captured = {}

        class FakeResponse:
            status_code = 200

            def json(self):
                return {"choices": [{"message": {"content": "ok"}}]}

        async def fake_forward(proxy, body):
            captured.update(body)
            return FakeResponse()

        record = SimpleNamespace(id=7, user=coro_of(user))
        with patch.object(gateway_service.api_key_repository, "get_by_key", new=AsyncMock(return_value=record)), \
             patch.object(gateway_service.proxy_repository, "get_by_slug_for_user", new=AsyncMock(return_value=make_proxy())), \
             patch.object(gateway_service.proxy_repository, "list_enabled_rules_for_proxy", new=AsyncMock(return_value=[])), \
             patch.object(gateway_service, "forward_upstream", new=AsyncMock(side_effect=fake_forward)):
            response = await gateway_service.handle_request(
                "Bearer lg-valid",
                {
                    "model": "gpt-4o",
                    "temperature": 0.7,
                    "messages": [{"role": "user", "content": "hi"}],
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(captured["model"], "gpt-4o-real")  # model 已替换为上游模型名
        self.assertEqual(captured["temperature"], 0.7)  # 其余参数透传

    async def test_upstream_error_passthrough(self) -> None:
        class FakeErrorResponse:
            status_code = 401

            def json(self):
                return {"error": {"message": "Incorrect API key provided", "type": "invalid_request_error"}}

        record = SimpleNamespace(id=7, user=coro_of(user))
        with patch.object(gateway_service.api_key_repository, "get_by_key", new=AsyncMock(return_value=record)), \
             patch.object(gateway_service.proxy_repository, "get_by_slug_for_user", new=AsyncMock(return_value=make_proxy())), \
             patch.object(gateway_service.proxy_repository, "list_enabled_rules_for_proxy", new=AsyncMock(return_value=[])), \
             patch.object(gateway_service, "forward_upstream", new=AsyncMock(return_value=FakeErrorResponse())):
            with self.assertRaises(ProxyGatewayError) as ctx:
                await gateway_service.handle_request(
                    "Bearer lg-valid",
                    {"model": "gpt-4o", "messages": [{"role": "user", "content": "hi"}]},
                )
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertEqual(ctx.exception.error_body["error"]["message"], "Incorrect API key provided")

    async def test_output_violation_discards_upstream(self) -> None:
        class FakeResponse:
            status_code = 200

            def json(self):
                return {"choices": [{"message": {"content": "包含机密字样"}}]}

        record = SimpleNamespace(id=7, user=coro_of(user))
        output_rule = make_rule(target=RuleTarget.OUTPUT.value)
        with patch.object(gateway_service.api_key_repository, "get_by_key", new=AsyncMock(return_value=record)), \
             patch.object(gateway_service.proxy_repository, "get_by_slug_for_user", new=AsyncMock(return_value=make_proxy())), \
             patch.object(gateway_service.proxy_repository, "list_enabled_rules_for_proxy",
                          new=AsyncMock(return_value=[output_rule])), \
             patch.object(gateway_service, "forward_upstream", new=AsyncMock(return_value=FakeResponse())):
            with self.assertRaises(ProxyGatewayError) as ctx:
                await gateway_service.handle_request(
                    "Bearer lg-valid",
                    {"model": "gpt-4o", "messages": [{"role": "user", "content": "hi"}]},
                )
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertEqual(ctx.exception.error_body["error"]["type"], "safety_violation")


if __name__ == "__main__":
    unittest.main()
