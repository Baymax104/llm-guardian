"""Unit tests for PasswordPolicyService."""

import unittest

from app.schemas.runtime_config import RuntimeConfig, SecurityRuntimeSettings
from app.services.password_service import PasswordPolicyService


def _service(**security_overrides) -> PasswordPolicyService:
    runtime = RuntimeConfig()
    runtime.security = SecurityRuntimeSettings(**security_overrides)
    return PasswordPolicyService(runtime)


class PasswordPolicyServiceTestCase(unittest.TestCase):
    def test_get_policy_returns_five_keys(self) -> None:
        policy = _service().get_policy()

        self.assertEqual(
            sorted(policy.keys()),
            [
                "password_min_length",
                "password_require_digits",
                "password_require_lowercase",
                "password_require_special",
                "password_require_uppercase",
            ],
        )
        self.assertEqual(policy["password_min_length"], 8)

    def test_generate_password_honors_required_classes(self) -> None:
        service = _service(
            password_min_length=12,
            password_require_uppercase=True,
            password_require_lowercase=True,
            password_require_digits=True,
            password_require_special=True,
        )

        password = service.generate_password()

        self.assertGreaterEqual(len(password), 12)
        self.assertTrue(any(c.isupper() for c in password))
        self.assertTrue(any(c.islower() for c in password))
        self.assertTrue(any(c.isdigit() for c in password))
        self.assertTrue(any(not c.isalnum() for c in password))

    def test_generate_password_never_below_configured_minimum(self) -> None:
        service = _service(password_min_length=16)

        self.assertGreaterEqual(len(service.generate_password(length=4)), 16)

    def test_validate_password_strength_failure_messages(self) -> None:
        service = _service(password_min_length=10)

        is_valid, message = service.validate_password_strength("Short1!")
        self.assertFalse(is_valid)
        self.assertEqual(message, "密码长度不能少于10个字符")

        is_valid, message = service.validate_password_strength("alllowercase123!")
        self.assertFalse(is_valid)
        self.assertEqual(message, "密码必须包含至少一个大写字母")

    def test_validate_password_strength_accepts_policy_compliant_password(self) -> None:
        service = _service()

        is_valid, message = service.validate_password_strength("Str0ng!Pass")
        self.assertTrue(is_valid)
        self.assertEqual(message, "")

    def test_strength_score_reports_suggestions(self) -> None:
        result = _service(password_min_length=12).get_password_strength_score("abc")

        # length: min(40, 3*4) = 12; lowercase class: +15.
        self.assertEqual(result["score"], 27)
        self.assertIn("密码长度至少应为12个字符", result["suggestions"])
        self.assertIn("添加大写字母可以提高密码强度", result["suggestions"])


if __name__ == "__main__":
    unittest.main()
