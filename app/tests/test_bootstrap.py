import tempfile
from pathlib import Path
import string
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import app.bootstrap.seeding as bootstrap
from app.core.container import Container
container = Container()
from app.schemas.runtime_config import LoggingRuntimeSettings, SecurityRuntimeSettings
from app.utils.password import (
    BOOTSTRAP_ADMIN_PASSWORD_CHARACTERS,
    BOOTSTRAP_ADMIN_PASSWORD_LENGTH,
    BOOTSTRAP_ADMIN_PASSWORD_SYMBOLS,
    generate_bootstrap_admin_password,
)


class BootstrapPasswordGenerationTestCase(unittest.TestCase):
    def test_generate_bootstrap_admin_password_uses_digits_and_symbols_only(self) -> None:
        password = generate_bootstrap_admin_password()

        self.assertEqual(len(password), BOOTSTRAP_ADMIN_PASSWORD_LENGTH)
        self.assertTrue(all(char in BOOTSTRAP_ADMIN_PASSWORD_CHARACTERS for char in password))
        self.assertTrue(any(char in string.digits for char in password))
        self.assertTrue(any(char in BOOTSTRAP_ADMIN_PASSWORD_SYMBOLS for char in password))


class InitSuperuserTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_blank_initial_password_auto_generates_bootstrap_password(self) -> None:
        generated_password = "12!@#34$%^&?"
        created_user = SimpleNamespace(username="admin")
        get_or_create_mock = AsyncMock(return_value=(created_user, True))

        with (
            patch.object(container.user_repository(), "exists_any", new=AsyncMock(return_value=False)),
            patch.object(bootstrap.settings, "INITIAL_ADMIN_PASSWORD", ""),
            patch("app.bootstrap.seeding.generate_bootstrap_admin_password", return_value=generated_password),
            patch("app.bootstrap.seeding.get_password_hash", return_value="hashed-password") as hash_mock,
            patch.object(container.user_repository(), "get_or_create_superuser", new=get_or_create_mock),
            patch.object(container.password_policy_service(), "validate_password_strength") as validate_mock,
            patch("app.bootstrap.seeding.emit_bootstrap_admin_password") as emit_mock,
        ):
            await bootstrap.init_superuser(container.user_repository(), container.password_policy_service())

        validate_mock.assert_not_called()
        hash_mock.assert_called_once_with(generated_password)
        get_or_create_mock.assert_awaited_once_with(
            "admin",
            defaults={
                "email": "admin@example.com",
                "nickname": "admin",
                "phone": None,
                "password": "hashed-password",
                "is_active": True,
                "is_superuser": True,
            },
        )
        emit_mock.assert_called_once_with("admin", generated_password)

    async def test_explicit_initial_password_still_uses_password_policy(self) -> None:
        explicit_password = "StrongPass1!"
        created_user = SimpleNamespace(username="admin")
        get_or_create_mock = AsyncMock(return_value=(created_user, True))

        with (
            patch.object(container.user_repository(), "exists_any", new=AsyncMock(return_value=False)),
            patch.object(bootstrap.settings, "INITIAL_ADMIN_PASSWORD", explicit_password),
            patch("app.bootstrap.seeding.get_password_hash", return_value="hashed-password") as hash_mock,
            patch.object(container.user_repository(), "get_or_create_superuser", new=get_or_create_mock),
            patch.object(
                container.password_policy_service(),
                "validate_password_strength",
                return_value=(True, ""),
            ) as validate_mock,
            patch("app.bootstrap.seeding.generate_bootstrap_admin_password") as generator_mock,
            patch("app.bootstrap.seeding.emit_bootstrap_admin_password") as emit_mock,
        ):
            await bootstrap.init_superuser(container.user_repository(), container.password_policy_service())

        validate_mock.assert_called_once_with(explicit_password)
        generator_mock.assert_not_called()
        hash_mock.assert_called_once_with(explicit_password)
        get_or_create_mock.assert_awaited_once()
        emit_mock.assert_not_called()


class BootstrapDatabaseTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_bootstrap_database_requires_committed_migrations(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch.object(bootstrap.settings, "BASE_DIR", Path(tmpdir)):
                with self.assertRaisesRegex(FileNotFoundError, "迁移目录不存在或为空"):
                    await bootstrap.bootstrap_database()

    async def test_bootstrap_database_propagates_upgrade_failures(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            migrations_dir = Path(tmpdir) / "migrations" / "models"
            migrations_dir.mkdir(parents=True)
            (migrations_dir / "0_initial.py").write_text("# migration\n", encoding="utf-8")

            command = MagicMock()
            command.init = AsyncMock()
            command.upgrade = AsyncMock(side_effect=RuntimeError("upgrade failed"))
            command.aclose = AsyncMock()

            with (
                patch.object(bootstrap.settings, "BASE_DIR", Path(tmpdir)),
                patch("app.bootstrap.seeding.Command", return_value=command),
            ):
                with self.assertRaisesRegex(RuntimeError, "upgrade failed"):
                    await bootstrap.bootstrap_database()

            command.init.assert_awaited_once()
            command.aclose.assert_awaited_once()


class EnsureDefaultsTestCase(unittest.IsolatedAsyncioTestCase):
    """运行时配置播种：幂等，仅缺失时写入，绝不覆盖已有记录。"""

    async def test_ensure_defaults_seeds_missing_keys_only(self) -> None:
        service = container.system_setting_service()

        async def fake_get_by_key(key: str):
            # application_config 已存在，其余 3 个 key 缺失
            return SimpleNamespace(key=key) if key == "application_config" else None

        with (
            patch.object(service.system_setting_repository, "get_by_key", new=AsyncMock(side_effect=fake_get_by_key)),
            patch.object(service.system_setting_repository, "set_value", new=AsyncMock()) as set_value_mock,
        ):
            await service.ensure_defaults()

        seeded_keys = [call.kwargs["key"] for call in set_value_mock.await_args_list]
        self.assertEqual(
            seeded_keys,
            ["logging_config", "security_config", "storage_config"],
        )
        # 已存在的 application_config 不被覆盖
        self.assertNotIn("application_config", seeded_keys)

        security_call = next(c for c in set_value_mock.await_args_list if c.kwargs["key"] == "security_config")
        self.assertEqual(security_call.kwargs["value"], SecurityRuntimeSettings().model_dump())

        logging_call = next(c for c in set_value_mock.await_args_list if c.kwargs["key"] == "logging_config")
        self.assertEqual(logging_call.kwargs["value"], LoggingRuntimeSettings().model_dump())

    async def test_ensure_defaults_skips_all_when_every_key_exists(self) -> None:
        service = container.system_setting_service()

        with (
            patch.object(
                service.system_setting_repository,
                "get_by_key",
                new=AsyncMock(return_value=SimpleNamespace(key="exists")),
            ),
            patch.object(service.system_setting_repository, "set_value", new=AsyncMock()) as set_value_mock,
        ):
            await service.ensure_defaults()

        set_value_mock.assert_not_awaited()


class BootstrapRepositoryPrimitivesTestCase(unittest.IsolatedAsyncioTestCase):
    """bootstrap 专用 repository 原语的调用形态锚定。"""

    async def test_add_role_appends_single_role(self) -> None:
        user = SimpleNamespace(roles=MagicMock())
        role = SimpleNamespace(id=1, name="管理员")
        user.roles.add = AsyncMock()

        await container.user_repository().add_role(user, role)

        user.roles.add.assert_awaited_once_with(role)

    async def test_list_user_roles_delegates_to_m2m(self) -> None:
        user = SimpleNamespace(roles=MagicMock())
        assigned = [SimpleNamespace(name="管理员")]
        user.roles.all = AsyncMock(return_value=assigned)

        result = await container.user_repository().list_user_roles(user)

        user.roles.all.assert_awaited_once()
        self.assertEqual(result, assigned)

    async def test_role_save_update_fields_persists_partial(self) -> None:
        role = SimpleNamespace(save=AsyncMock())

        await container.role_repository().save_update_fields(role, ["menu_paths", "updated_at"])

        role.save.assert_awaited_once_with(update_fields=["menu_paths", "updated_at"])

    async def test_api_list_all_ids_uses_flat_values(self) -> None:
        model_mock = MagicMock()
        model_mock.all.return_value.values_list = AsyncMock(return_value=[1, 2, 3])

        with patch.object(container.api_repository(), "model", model_mock):
            result = await container.api_repository().list_all_ids()

        self.assertEqual(result, [1, 2, 3])
        model_mock.all.return_value.values_list.assert_awaited_once_with("id", flat=True)


if __name__ == "__main__":
    unittest.main()
