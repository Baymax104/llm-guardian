import unittest
from unittest.mock import AsyncMock, patch

import httpx

from app.services.safety_review_service import (
    INTENSITY_THRESHOLDS,
    SafetyReviewService,
    build_review_messages,
    parse_risk_score,
)


class ParseRiskScoreTestCase(unittest.TestCase):
    def test_plain_integer(self) -> None:
        self.assertEqual(parse_risk_score("85"), 85)
        self.assertEqual(parse_risk_score("  0  "), 0)
        self.assertEqual(parse_risk_score("100"), 100)

    def test_first_integer_in_text(self) -> None:
        self.assertEqual(parse_risk_score("风险分数：85"), 85)
        self.assertEqual(parse_risk_score("score is 42."), 42)

    def test_invalid_values(self) -> None:
        self.assertIsNone(parse_risk_score("150"))  # 超出 0-100
        self.assertIsNone(parse_risk_score("abc"))
        self.assertIsNone(parse_risk_score(""))
        self.assertIsNone(parse_risk_score(None))


class IntensityThresholdTestCase(unittest.TestCase):
    def test_threshold_ordering(self) -> None:
        self.assertEqual(INTENSITY_THRESHOLDS, {"loose": 80, "standard": 60, "strict": 40})

    def test_is_violation_strictly_above_threshold(self) -> None:
        service = SafetyReviewService()
        self.assertFalse(service.is_violation(80, "loose"))  # 等于阈值不违规
        self.assertTrue(service.is_violation(81, "loose"))
        self.assertTrue(service.is_violation(61, "standard"))
        self.assertTrue(service.is_violation(41, "strict"))
        self.assertFalse(service.is_violation(40, "strict"))
        self.assertFalse(service.is_violation(None, "strict"))  # fail-open 放行


class BuildMessagesTestCase(unittest.TestCase):
    def test_template_embeds_user_prompt(self) -> None:
        messages = build_review_messages("禁止越狱", "判定文本")
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("禁止越狱", messages[0]["content"])
        self.assertIn("0 到 100", messages[0]["content"])
        self.assertEqual(messages[1], {"role": "user", "content": "判定文本"})


class ReviewFailOpenTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_timeout_fail_open(self) -> None:
        service = SafetyReviewService()

        def raise_timeout(*args, **kwargs):
            raise httpx.ReadTimeout("timeout")

        with patch("app.services.safety_review_service.httpx.AsyncClient", side_effect=httpx.ReadTimeout("timeout")):
            score = await service.review(
                type("M", (), {"model": "gpt", "base_url": "https://x", "api_key": "k"})(),
                "prompt",
                "text",
            )
        self.assertIsNone(score)


if __name__ == "__main__":
    unittest.main()
