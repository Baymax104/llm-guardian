"""Password policy domain service.

Strategy logic (policy exposure, generation, strength validation and scoring)
driven by the runtime security configuration; constructor injection replaces
the old lazy container lookup inside ``app.utils.password``.
"""

from __future__ import annotations

import re
import secrets
import string
from typing import Dict, List, Optional, Tuple, Union

from app.schemas.runtime_config import RuntimeConfig
from app.utils.password import validate_bcrypt_password_length

# Character class required by the "special characters" policy rule.
SPECIAL_CHARACTERS = '!@#$%^&*(),.?":{}|<>'


class PasswordPolicyService:
    """Password policy service backed by runtime security settings."""

    def __init__(self, runtime_config: RuntimeConfig) -> None:
        self.runtime_config = runtime_config

    def get_policy(self) -> Dict[str, Union[int, bool]]:
        """Return the active password policy as a plain dict."""
        security = self.runtime_config.security
        return {
            "password_min_length": security.password_min_length,
            "password_require_uppercase": security.password_require_uppercase,
            "password_require_lowercase": security.password_require_lowercase,
            "password_require_digits": security.password_require_digits,
            "password_require_special": security.password_require_special,
        }

    def generate_password(self, length: Optional[int] = None) -> str:
        """
        Generate a random password honoring the configured policy.

        :param length: Desired password length (never below the configured minimum).
        :return: Random password.
        """
        security = self.runtime_config.security
        min_length = security.password_min_length
        actual_length = length if length and length >= min_length else min_length

        # Determine the character set from the configured policy.
        characters = string.ascii_lowercase  # Base character set (lowercase letters).

        if security.password_require_uppercase:
            characters += string.ascii_uppercase
        if security.password_require_digits:
            characters += string.digits
        if security.password_require_special:
            characters += SPECIAL_CHARACTERS

        # Ensure the password includes each required character class.
        password_chars = []

        if security.password_require_lowercase:
            password_chars.append(secrets.choice(string.ascii_lowercase))
        if security.password_require_uppercase:
            password_chars.append(secrets.choice(string.ascii_uppercase))
        if security.password_require_digits:
            password_chars.append(secrets.choice(string.digits))
        if security.password_require_special:
            password_chars.append(secrets.choice(SPECIAL_CHARACTERS))

        remaining_length = actual_length - len(password_chars)
        for _ in range(remaining_length):
            password_chars.append(secrets.choice(characters))

        secrets.SystemRandom().shuffle(password_chars)

        return "".join(password_chars)

    def validate_password_strength(self, password: str) -> Tuple[bool, str]:
        """
        Validate password strength against the configured policy.

        :param password: Password to validate.
        :return: (whether validation passed, failure reason)
        """
        security = self.runtime_config.security

        if len(password) < security.password_min_length:
            return False, f"密码长度不能少于{security.password_min_length}个字符"

        is_valid, message = validate_bcrypt_password_length(password)
        if not is_valid:
            return False, message

        if security.password_require_uppercase and not re.search(r"[A-Z]", password):
            return False, "密码必须包含至少一个大写字母"

        if security.password_require_lowercase and not re.search(r"[a-z]", password):
            return False, "密码必须包含至少一个小写字母"

        if security.password_require_digits and not re.search(r"\d", password):
            return False, "密码必须包含至少一个数字"

        if security.password_require_special and not re.search(f"[{re.escape(SPECIAL_CHARACTERS)}]", password):
            return False, "密码必须包含至少一个特殊字符"

        return True, ""

    def get_password_strength_score(self, password: str) -> Dict[str, Union[int, List[str]]]:
        """
        Return a password-strength score and improvement suggestions.

        :param password: Password.
        :return: Strength score (0-100) and improvement suggestions.
        """
        score = 0
        suggestions = []

        # Base length score, capped at 40 points.
        score += min(40, len(password) * 4)

        min_length = self.runtime_config.security.password_min_length
        if len(password) < min_length:
            suggestions.append(f"密码长度至少应为{min_length}个字符")

        if re.search(r"[a-z]", password):
            score += 15
        else:
            suggestions.append("添加小写字母可以提高密码强度")

        if re.search(r"[A-Z]", password):
            score += 15
        else:
            suggestions.append("添加大写字母可以提高密码强度")

        if re.search(r"\d", password):
            score += 15
        else:
            suggestions.append("添加数字可以提高密码强度")

        if re.search(f"[{re.escape(SPECIAL_CHARACTERS)}]", password):
            score += 15
        else:
            suggestions.append("添加特殊字符可以提高密码强度")

        return {"score": score, "suggestions": suggestions}
