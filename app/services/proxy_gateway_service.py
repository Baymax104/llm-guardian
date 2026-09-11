"""代理网关编排：鉴权、代理定位、双向规则审核与上游转发（OpenAI 兼容）。"""

from __future__ import annotations

import asyncio
import json
import time
from typing import AsyncIterator

import httpx

from app.core.exceptions import AuthenticationError
from app.models import Proxy, SafetyRule, User
from app.models.enums import CallOutcome, RuleTarget, SafetyRuleType
from app.repositories.api_key_repository import ApiKeyRepository
from app.repositories.call_log_repository import CallLogRepository
from app.repositories.proxy_repository import ProxyRepository
from app.repositories.safety_model_repository import SafetyModelRepository
from app.services.rule_engine import evaluate_basic_rule
from app.services.safety_review_service import SafetyReviewService
from app.utils.log_control import logger

# 上游转发超时（秒）：LLM 响应较慢，连接/读取分别放宽
UPSTREAM_CONNECT_TIMEOUT = 10.0
UPSTREAM_READ_TIMEOUT = 300.0

VIOLATION_MESSAGE_TEMPLATE = "内容已被安全策略拦截：{rule_name}"


def build_openai_error(message: str, error_type: str, code: str | None = None) -> dict:
    """构造 OpenAI 兼容错误对象。"""
    error: dict = {"message": message, "type": error_type}
    if code:
        error["code"] = code
    return {"error": error}


def extract_last_user_message(messages: list | None) -> str | None:
    """提取请求 messages 中最后一条 user 消息的文本内容。"""
    if not isinstance(messages, list):
        return None
    for message in reversed(messages):
        if not isinstance(message, dict) or message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str) and content:
            return content
        if isinstance(content, list):  # 多段内容取文本部分拼接
            parts = [part.get("text", "") for part in content if isinstance(part, dict) and isinstance(part.get("text"), str)]
            text = "".join(parts).strip()
            return text or None
    return None


def extract_stream_delta_content(raw_chunk: bytes) -> str:
    """从上游 SSE 原始 chunk 中提取增量文本（可能含多个 data: 行）。"""
    accumulated = ""
    try:
        text = raw_chunk.decode("utf-8", errors="ignore")
    except Exception:
        return accumulated
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        payload = line[len("data:") :].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            body = json.loads(payload)
        except json.JSONDecodeError:
            continue
        try:
            delta = body["choices"][0]["delta"]
            content = delta.get("content")
            if isinstance(content, str):
                accumulated += content
        except (KeyError, IndexError, TypeError, AttributeError):
            continue
    return accumulated


class ProxyGatewayError(Exception):
    """网关内部控制流异常：携带 OpenAI 兼容错误体与 HTTP 状态码。"""

    def __init__(self, status_code: int, error_body: dict) -> None:
        super().__init__(error_body.get("error", {}).get("message", ""))
        self.status_code = status_code
        self.error_body = error_body


class ProxyGatewayService:
    def __init__(
        self,
        api_key_repository: ApiKeyRepository,
        proxy_repository: ProxyRepository,
        safety_model_repository: SafetyModelRepository,
        safety_review_service: SafetyReviewService,
        call_log_repository: CallLogRepository,
    ) -> None:
        self.api_key_repository = api_key_repository
        self.proxy_repository = proxy_repository
        self.safety_model_repository = safety_model_repository
        self.safety_review_service = safety_review_service
        self.call_log_repository = call_log_repository

    async def authenticate(self, authorization: str | None) -> User:
        """以代理层 API Key 确定用户身份。"""
        user, _ = await self._authenticate_full(authorization)
        return user

    async def _authenticate_full(self, authorization: str | None) -> tuple[User, int | None]:
        """鉴权并返回 (用户, API Key ID)——埋点需要密钥归属。"""
        if not authorization or not authorization.startswith("Bearer "):
            raise ProxyGatewayError(401, build_openai_error("缺少或格式错误的 API Key", "invalid_api_key", "invalid_api_key"))
        key = authorization[len("Bearer ") :].strip()
        record = await self.api_key_repository.get_by_key(key)
        if not record:
            raise ProxyGatewayError(401, build_openai_error("无效的 API Key", "invalid_api_key", "invalid_api_key"))
        user = await record.user  # type: ignore[assignment]
        if not user.is_active:
            raise ProxyGatewayError(401, build_openai_error("用户已被禁用", "invalid_api_key", "invalid_api_key"))
        return user, record.id

    def _log_call(
        self,
        call_ctx: dict,
        *,
        stream: bool,
        outcome: str,
        blocked_rule: SafetyRule | None = None,
        error_message: str | None = None,
    ) -> None:
        """fire-and-forget 落库一条调用明细（失败仅告警，不影响请求链路）。"""
        duration_ms = int((time.monotonic() - call_ctx["start"]) * 1000)
        data = {
            "user_id": call_ctx["user_id"],
            "proxy_id": call_ctx["proxy_id"],
            "proxy_name": call_ctx["proxy_name"],
            "api_key_id": call_ctx.get("api_key_id"),
            "stream": stream,
            "outcome": outcome,
            "blocked_rule_id": blocked_rule.id if blocked_rule else None,
            "blocked_rule_name": blocked_rule.name if blocked_rule else None,
            "duration_ms": duration_ms,
            "error_message": (error_message[:200] if error_message else None),
        }
        asyncio.create_task(self._safe_add_log(data))

    async def _safe_add_log(self, data: dict) -> None:
        try:
            await self.call_log_repository.add_log(data)
        except Exception as exc:  # noqa: BLE001 埋点失败不阻塞链路
            logger.warning(f"Call log write failed: {type(exc).__name__}: {exc}")

    async def locate_proxy(self, user_id: int, slug: str | None) -> Proxy:
        """按调用标识在该用户范围内定位启用的代理。"""
        if not slug:
            raise ProxyGatewayError(400, build_openai_error("缺少 model 参数（调用标识）", "invalid_request_error", "proxy_not_specified"))
        proxy = await self.proxy_repository.get_by_slug_for_user(user_id, slug)
        if not proxy:
            raise ProxyGatewayError(404, build_openai_error(f"代理不存在: {slug}", "invalid_request_error", "proxy_not_found"))
        if not proxy.enabled:
            raise ProxyGatewayError(400, build_openai_error(f"代理已停用: {slug}", "invalid_request_error", "proxy_disabled"))
        return proxy

    async def check_rules(self, rules: list[SafetyRule], target: RuleTarget, text: str) -> SafetyRule | None:
        """执行指定判定对象的规则；返回首条违规规则（无违规返回 None）。

        基础规则即时评估；AI 规则 fail-open（失败放行）。
        """
        for rule in rules:
            if rule.target != target.value:
                continue
            if rule.rule_type == SafetyRuleType.AI.value:
                violated = await self._check_ai_rule(rule, text)
            else:
                violated = evaluate_basic_rule(rule.rule_type, rule.config or {}, text)
            if violated:
                return rule
        return None

    async def _check_ai_rule(self, rule: SafetyRule, text: str) -> bool:
        config = rule.config or {}
        model = await self.safety_model_repository.get(config.get("model_id"))
        if not model:
            logger.warning(f"AI rule {rule.id} references missing safety model {config.get('model_id')}; fail-open")
            return False
        score = await self.safety_review_service.review(model, config.get("prompt", ""), text)
        return self.safety_review_service.is_violation(score, config.get("intensity", "standard"))

    async def handle_request(self, authorization: str | None, body: dict) -> "httpx.Response":
        """非流式请求：输入审核 + 转发 + 输出审核。

        Returns:
            httpx.Response: 上游成功响应（调用方透传）；鉴权/定位/违规以 ProxyGatewayError 抛出
        """
        user, api_key_id = await self._authenticate_full(authorization)
        proxy = await self.locate_proxy(user.id, body.get("model"))

        # 埋点上下文：已通过鉴权并定位到代理的请求才纳入统计口径
        call_ctx = {
            "user_id": user.id,
            "proxy_id": proxy.id,
            "proxy_name": proxy.name,
            "api_key_id": api_key_id,
            "start": time.monotonic(),
        }

        rules = await self.proxy_repository.list_enabled_rules_for_proxy(proxy.id)

        # 输入审核：最后一条 user 消息
        input_text = extract_last_user_message(body.get("messages"))
        if input_text:
            violated = await self.check_rules(rules, RuleTarget.INPUT, input_text)
            if violated:
                self._log_call(call_ctx, stream=False, outcome=CallOutcome.BLOCKED.value, blocked_rule=violated)
                raise ProxyGatewayError(
                    400,
                    build_openai_error(
                        VIOLATION_MESSAGE_TEMPLATE.format(rule_name=violated.name),
                        "safety_violation",
                        "safety_violation",
                    ),
                )

        # 转发：model 替换为上游模型名，其余参数透传
        upstream_body = {**body, "model": proxy.upstream_model}
        try:
            response = await self.forward_upstream(proxy, upstream_body)
        except httpx.HTTPError as exc:
            logger.warning(f"Upstream request failed: {type(exc).__name__}: {exc}")
            self._log_call(call_ctx, stream=False, outcome=CallOutcome.UPSTREAM_ERROR.value, error_message="上游服务请求失败")
            raise ProxyGatewayError(502, build_openai_error("上游服务请求失败", "api_error", "upstream_error")) from exc

        if response.status_code >= 400:
            try:
                error_body = response.json()
            except ValueError:
                error_body = build_openai_error("上游服务错误", "api_error", "upstream_error")
            self._log_call(
                call_ctx,
                stream=False,
                outcome=CallOutcome.UPSTREAM_ERROR.value,
                error_message=f"上游错误 HTTP {response.status_code}",
            )
            raise ProxyGatewayError(response.status_code, error_body)

        # 输出审核
        output_text = self._extract_completion_text(response)
        if output_text:
            violated = await self.check_rules(rules, RuleTarget.OUTPUT, output_text)
            if violated:
                self._log_call(call_ctx, stream=False, outcome=CallOutcome.BLOCKED.value, blocked_rule=violated)
                raise ProxyGatewayError(
                    400,
                    build_openai_error(
                        VIOLATION_MESSAGE_TEMPLATE.format(rule_name=violated.name),
                        "safety_violation",
                        "safety_violation",
                    ),
                )
        self._log_call(call_ctx, stream=False, outcome=CallOutcome.SUCCESS.value)
        return response

    async def open_stream(
        self, authorization: str | None, body: dict
    ) -> tuple[list[SafetyRule], "httpx.AsyncClient", "httpx.Response", dict]:
        """流式请求前置：鉴权、定位、输入审核、打开上游流。

        Returns:
            (rules, client, response, call_ctx)：call_ctx 供 stream_relay 出口埋点

        Raises:
            ProxyGatewayError: 鉴权/定位/输入审核失败
        """
        user, api_key_id = await self._authenticate_full(authorization)
        proxy = await self.locate_proxy(user.id, body.get("model"))

        call_ctx = {
            "user_id": user.id,
            "proxy_id": proxy.id,
            "proxy_name": proxy.name,
            "api_key_id": api_key_id,
            "start": time.monotonic(),
        }

        rules = await self.proxy_repository.list_enabled_rules_for_proxy(proxy.id)

        input_text = extract_last_user_message(body.get("messages"))
        if input_text:
            violated = await self.check_rules(rules, RuleTarget.INPUT, input_text)
            if violated:
                self._log_call(call_ctx, stream=True, outcome=CallOutcome.BLOCKED.value, blocked_rule=violated)
                raise ProxyGatewayError(
                    400,
                    build_openai_error(
                        VIOLATION_MESSAGE_TEMPLATE.format(rule_name=violated.name),
                        "safety_violation",
                        "safety_violation",
                    ),
                )

        upstream_body = {**body, "model": proxy.upstream_model}
        try:
            client = httpx.AsyncClient(
                timeout=httpx.Timeout(UPSTREAM_READ_TIMEOUT, connect=UPSTREAM_CONNECT_TIMEOUT)
            )
            request = client.build_request(
                "POST",
                f"{proxy.base_url.rstrip('/')}/chat/completions",
                json=upstream_body,
                headers={"Authorization": f"Bearer {proxy.upstream_api_key}"},
            )
            response = await client.send(request, stream=True)
        except httpx.HTTPError as exc:
            self._log_call(call_ctx, stream=True, outcome=CallOutcome.UPSTREAM_ERROR.value, error_message="上游服务请求失败")
            raise ProxyGatewayError(502, build_openai_error("上游服务请求失败", "api_error", "upstream_error")) from exc

        if response.status_code >= 400:
            content = await response.aread()
            await response.aclose()
            await client.aclose()
            try:
                error_body = json.loads(content)
            except (json.JSONDecodeError, UnicodeDecodeError):
                error_body = build_openai_error("上游服务错误", "api_error", "upstream_error")
            self._log_call(
                call_ctx,
                stream=True,
                outcome=CallOutcome.UPSTREAM_ERROR.value,
                error_message=f"上游错误 HTTP {response.status_code}",
            )
            raise ProxyGatewayError(response.status_code, error_body)

        return rules, client, response, call_ctx

    async def forward_upstream(self, proxy: Proxy, body: dict) -> "httpx.Response":
        """非流式转发上游。"""
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(UPSTREAM_READ_TIMEOUT, connect=UPSTREAM_CONNECT_TIMEOUT)
        ) as client:
            return await client.post(
                f"{proxy.base_url.rstrip('/')}/chat/completions",
                json=body,
                headers={"Authorization": f"Bearer {proxy.upstream_api_key}"},
            )

    @staticmethod
    def _extract_completion_text(response: "httpx.Response") -> str | None:
        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
            return content if isinstance(content, str) and content else None
        except (ValueError, KeyError, IndexError, TypeError):
            return None

    async def stream_relay(
        self,
        rules: list[SafetyRule],
        client: "httpx.AsyncClient",
        response: "httpx.Response",
        call_ctx: dict | None = None,
    ) -> AsyncIterator[bytes]:
        """流式转发：逐 chunk 透传 + 基础输出规则累积审核 + 流末 AI 审核。

        - 基础规则命中 → 立即断开上游，输出违规 error event 与 [DONE]
        - 流结束后对完整文本执行 AI 规则（fail-open），违规则在 [DONE] 前输出违规标记 event
        """
        outcome = CallOutcome.SUCCESS.value  # 默认成功：客户端断连（GeneratorExit）也算 success
        blocked_rule_log: SafetyRule | None = None
        error_message: str | None = None
        try:
            accumulated = ""
            violated_rule: SafetyRule | None = None
            saw_done = False

            async for chunk in response.aiter_raw():
                if violated_rule is None:
                    delta_text = extract_stream_delta_content(chunk)
                    if delta_text:
                        accumulated += delta_text
                        # 仅执行低成本基础规则的逐增量审核
                        for rule in rules:
                            if rule.target != RuleTarget.OUTPUT.value:
                                continue
                            if rule.rule_type == SafetyRuleType.AI.value:
                                continue
                            if evaluate_basic_rule(rule.rule_type, rule.config or {}, accumulated):
                                violated_rule = rule
                                break
                if b"[DONE]" in chunk:
                    saw_done = True
                yield chunk
                if violated_rule is not None:
                    break

            if violated_rule is not None:
                outcome = CallOutcome.BLOCKED.value
                blocked_rule_log = violated_rule
                error_event = build_openai_error(
                    VIOLATION_MESSAGE_TEMPLATE.format(rule_name=violated_rule.name),
                    "safety_violation",
                    "safety_violation",
                )
                yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n".encode("utf-8")
                if not saw_done:
                    yield b"data: [DONE]\n\n"
            else:
                # 流式 AI 规则：对完整累积文本审核一次（fail-open），违规输出结束标记 event
                if accumulated and any(r.rule_type == SafetyRuleType.AI.value and r.target == RuleTarget.OUTPUT.value for r in rules):
                    violated = await self.check_rules(rules, RuleTarget.OUTPUT, accumulated)
                    if violated:
                        outcome = CallOutcome.BLOCKED.value
                        blocked_rule_log = violated
                        error_event = build_openai_error(
                            VIOLATION_MESSAGE_TEMPLATE.format(rule_name=violated.name),
                            "safety_violation",
                            "safety_violation",
                        )
                        yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n".encode("utf-8")
                        if not saw_done:
                            yield b"data: [DONE]\n\n"
        except httpx.HTTPError as exc:
            outcome = CallOutcome.UPSTREAM_ERROR.value
            error_message = f"上游流读取失败: {type(exc).__name__}"
            raise
        finally:
            await response.aclose()
            await client.aclose()
            if call_ctx is not None:
                self._log_call(
                    call_ctx,
                    stream=True,
                    outcome=outcome,
                    blocked_rule=blocked_rule_log,
                    error_message=error_message,
                )
