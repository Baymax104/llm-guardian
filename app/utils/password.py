"""Pure password hashing utilities.

Only stateless crypto helpers and the bootstrap-only password generator live
here; policy-driven logic (generation honoring runtime settings, strength
validation, scoring) belongs to ``app.services.password_service``.
"""

import secrets
import string
from typing import Tuple

import bcrypt


BCRYPT_MAX_PASSWORD_BYTES = 72
BOOTSTRAP_ADMIN_PASSWORD_LENGTH = 12
BOOTSTRAP_ADMIN_PASSWORD_SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?/"
BOOTSTRAP_ADMIN_PASSWORD_CHARACTERS = string.digits + BOOTSTRAP_ADMIN_PASSWORD_SYMBOLS


def validate_bcrypt_password_length(password: str) -> Tuple[bool, str]:
    """
    Validate bcrypt's maximum supported password byte length.

    Starting with bcrypt 5.0.0, passwords longer than 72 bytes raise ValueError directly.
    We perform a single pre-check here to avoid turning a hashing failure into a 500 response.
    """
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > BCRYPT_MAX_PASSWORD_BYTES:
        return False, f"密码长度不能超过{BCRYPT_MAX_PASSWORD_BYTES}个字节"
    return True, ""


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password.
    :param plain_password: Plain-text password.
    :param hashed_password: Hashed password.
    :return: Verification result.
    """
    try:
        # Convert strings to bytes.
        plain_bytes = plain_password.encode("utf-8")
        hashed_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(plain_bytes, hashed_bytes)
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    """
    Return the password hash.
    :param password: Plain-text password.
    :return: Hashed password.
    """
    is_valid, message = validate_bcrypt_password_length(password)
    if not is_valid:
        raise ValueError(message)

    # Generate a salt and hash the password.
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def generate_bootstrap_admin_password(length: int = BOOTSTRAP_ADMIN_PASSWORD_LENGTH) -> str:
    """
    Generate the bootstrap-only administrator password.

    This password uses only digits and symbols to avoid depending on the regular password policy configuration.
    """
    if length < 2:
        raise ValueError("首次引导密码长度不能少于2个字符")

    password_chars = [
        secrets.choice(string.digits),
        secrets.choice(BOOTSTRAP_ADMIN_PASSWORD_SYMBOLS),
    ]

    for _ in range(length - len(password_chars)):
        password_chars.append(secrets.choice(BOOTSTRAP_ADMIN_PASSWORD_CHARACTERS))

    secrets.SystemRandom().shuffle(password_chars)
    return "".join(password_chars)
