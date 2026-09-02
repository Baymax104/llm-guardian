import os
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest.mock import patch

from app.settings.config import Settings


class SettingsEnvParsingTestCase(unittest.TestCase):
    def load_settings(self, env_content: str) -> Settings:
        normalized_content = textwrap.dedent(env_content).strip()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text(f"{normalized_content}\n", encoding="utf-8")

            with patch.dict(os.environ, {}, clear=True):
                return Settings(_env_file=env_file)

    def test_blank_optional_booleans_use_derived_defaults(self) -> None:
        settings = self.load_settings(
            """
            APP_ENV=dev
            SERVER_RELOAD=
            REFRESH_TOKEN_COOKIE_SECURE=
            """
        )

        self.assertIsNone(settings.SERVER_RELOAD)
        self.assertIsNone(settings.REFRESH_TOKEN_COOKIE_SECURE)
        self.assertTrue(settings.server_reload_enabled)
        self.assertFalse(settings.refresh_token_cookie_secure)

    def test_explicit_boolean_overrides_still_parse(self) -> None:
        settings = self.load_settings(
            """
            APP_ENV=prod
            SECRET_KEY=production_secret_key_that_is_long_enough_1234567890
            SERVER_RELOAD=true
            REFRESH_TOKEN_COOKIE_SECURE=false
            """
        )

        self.assertTrue(settings.SERVER_RELOAD)
        self.assertFalse(settings.REFRESH_TOKEN_COOKIE_SECURE)
        self.assertTrue(settings.server_reload_enabled)
        self.assertFalse(settings.refresh_token_cookie_secure)

    def test_dev_generates_secret_key_when_missing(self) -> None:
        settings = self.load_settings(
            """
            APP_ENV=dev
            """
        )

        self.assertGreaterEqual(len(settings.SECRET_KEY), 32)

    def test_long_form_app_env_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "APP_ENV 仅支持 dev 或 prod"):
            self.load_settings(
                """
                APP_ENV=development
                """
            )

    def test_login_page_image_env_values_are_ignored(self) -> None:
        settings = self.load_settings(
            """
            APP_ENV=dev
            LOGIN_PAGE_IMAGE_URL=https://example.com/login-cover.png
            LOGIN_PAGE_IMAGE_MODE=cover
            LOGIN_PAGE_IMAGE_ZOOM=2
            LOGIN_PAGE_IMAGE_POSITION_X=12
            LOGIN_PAGE_IMAGE_POSITION_Y=88
            """
        )

        # 运行时配置不驻留 Settings：env 值不产生任何字段（extra=ignore）
        self.assertFalse(hasattr(settings, "LOGIN_PAGE_IMAGE_URL"))
        self.assertFalse(hasattr(settings, "LOGIN_PAGE_IMAGE_MODE"))
        self.assertFalse(hasattr(settings, "LOGIN_PAGE_IMAGE_ZOOM"))
        self.assertFalse(hasattr(settings, "LOGIN_PAGE_IMAGE_POSITION_X"))
        self.assertFalse(hasattr(settings, "LOGIN_PAGE_IMAGE_POSITION_Y"))

    def test_jwt_audience_and_issuer_env_values_are_ignored(self) -> None:
        settings = self.load_settings(
            """
            APP_ENV=dev
            JWT_AUDIENCE=custom-audience
            JWT_ISSUER=custom-issuer
            """
        )

        self.assertFalse(hasattr(settings, "JWT_AUDIENCE"))
        self.assertFalse(hasattr(settings, "JWT_ISSUER"))

    def test_upload_dirs_default_to_uploads(self) -> None:
        settings = self.load_settings(
            """
            APP_ENV=dev
            """
        )

        self.assertEqual(settings.LOCAL_UPLOAD_DIR, "uploads")
        self.assertEqual(settings.OSS_UPLOAD_DIR, "uploads")

    def test_upload_dirs_accept_valid_relative_paths(self) -> None:
        settings = self.load_settings(
            """
            APP_ENV=dev
            LOCAL_UPLOAD_DIR=data/uploads
            OSS_UPLOAD_DIR=oss-assets
            """
        )

        self.assertEqual(settings.LOCAL_UPLOAD_DIR, "data/uploads")
        self.assertEqual(settings.OSS_UPLOAD_DIR, "oss-assets")

    def test_upload_dirs_reject_absolute_paths(self) -> None:
        with self.assertRaisesRegex(ValueError, "上传目录必须为相对路径"):
            self.load_settings(
                """
                APP_ENV=dev
                LOCAL_UPLOAD_DIR=/absolute/path
                """
            )

        with self.assertRaisesRegex(ValueError, "上传目录必须为相对路径"):
            self.load_settings(
                """
                APP_ENV=dev
                OSS_UPLOAD_DIR=C:\\uploads
                """
            )

    def test_upload_dirs_reject_parent_traversal_segments(self) -> None:
        with self.assertRaisesRegex(ValueError, "上传目录不能包含 '\\.\\.' 段"):
            self.load_settings(
                """
                APP_ENV=dev
                LOCAL_UPLOAD_DIR=../escaped
                """
            )


if __name__ == "__main__":
    unittest.main()
