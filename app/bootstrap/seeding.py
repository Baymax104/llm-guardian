"""Bootstrap orchestration for CLI seeding commands.

Every ``init_*`` / ``sync_*`` function declares its concrete dependencies in
the signature (no container access inside). ``seed_base_data`` is the only
composition root that touches the container, resolving dependencies once and
distributing them.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from aerich import Command
from tortoise import Tortoise

from app.api.catalog import build_api_catalog_route_definitions
from app.core.container import Container
from app.repositories.api_repository import ApiRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.services.api_admin_service import ApiAdminService
from app.services.navigation import SAFETY_MODULE_MENU_PATHS, get_default_role_menu_paths
from app.services.password_service import PasswordPolicyService
from app.settings import settings
from app.utils.log_control import logger
from app.utils.password import generate_bootstrap_admin_password, get_password_hash


async def ensure_database_connection() -> None:
    """Ensure Tortoise has been initialized for the current operation."""
    if not getattr(Tortoise, "_inited", False):
        raise RuntimeError("Database context is not initialized")


async def bootstrap_database() -> None:
    """
    Apply committed database migrations.
    """
    migrations_dir = Path(settings.BASE_DIR) / "migrations" / "models"
    has_migration_files = migrations_dir.exists() and any(migrations_dir.glob("*.py"))
    if not has_migration_files:
        raise FileNotFoundError(f"迁移目录不存在或为空: {migrations_dir}")

    command = Command(tortoise_config=settings.tortoise_orm)
    try:
        await command.init()
        upgraded = await asyncio.shield(command.upgrade(run_in_transaction=True))
        if upgraded:
            logger.info(f"Applied database migrations: {upgraded}")
        else:
            logger.info("Database migrations are already up to date")
    finally:
        await command.aclose()


async def init_superuser(
    user_repository: UserRepository,
    password_policy_service: PasswordPolicyService,
) -> None:
    if await user_repository.exists_any():
        return

    initial_password = settings.INITIAL_ADMIN_PASSWORD.strip()
    generated_password: str | None = None

    if initial_password:
        is_valid, message = password_policy_service.validate_password_strength(initial_password)
        if not is_valid:
            raise RuntimeError(f"INITIAL_ADMIN_PASSWORD does not satisfy the password policy: {message}")
    else:
        initial_password = generate_bootstrap_admin_password()
        generated_password = initial_password

    admin_user, created = await user_repository.get_or_create_superuser(
        settings.INITIAL_ADMIN_USERNAME,
        defaults={
            "email": settings.INITIAL_ADMIN_EMAIL,
            "nickname": settings.INITIAL_ADMIN_NICKNAME,
            "phone": None,
            "password": get_password_hash(initial_password),
            "is_active": True,
            "is_superuser": True,
        },
    )
    if not created:
        return

    logger.info(f"Initialized admin account: {admin_user.username}")
    if generated_password is not None:
        emit_bootstrap_admin_password(admin_user.username, generated_password)


def emit_bootstrap_admin_password(username: str, password: str) -> None:
    logger.warning(
        "A bootstrap superuser password was generated automatically. Copy this one-time password from the current "
        "startup console and rotate it immediately."
    )
    print(
        "\n".join(
            [
                "",
                "================ INITIAL ADMIN PASSWORD ================",
                f"username: {username}",
                f"password: {password}",
                "This password is shown only during first bootstrap.",
                "Rotate it immediately after the first login.",
                "========================================================",
                "",
            ]
        ),
        file=sys.stderr,
        flush=True,
    )


async def init_roles(role_repository: RoleRepository) -> None:
    if await role_repository.exists_any():
        return

    await role_repository.create(
        {
            "name": "管理员",
            "desc": "管理员角色",
            "menu_paths": get_default_role_menu_paths("管理员"),
            "api_ids": [],
        }
    )
    await role_repository.create(
        {
            "name": "普通用户",
            "desc": "普通用户角色",
            "menu_paths": get_default_role_menu_paths("普通用户"),
            "api_ids": [],
        }
    )
    logger.info("Initialized default roles")


async def init_user_roles(user_repository: UserRepository, role_repository: RoleRepository) -> None:
    """Ensure the superuser has the default administrator role."""
    admin_role = await role_repository.get_by_name("管理员")
    if not admin_role:
        logger.warning("Administrator role not found; skipping role assignment")
        return

    admin_user = await user_repository.get_by_username(settings.INITIAL_ADMIN_USERNAME)
    if not admin_user or not admin_user.is_superuser:
        logger.warning("Superuser not found; skipping role assignment")
        return

    user_roles = await user_repository.list_user_roles(admin_user)
    admin_role_assigned = any(role.name == "管理员" for role in user_roles)
    if admin_role_assigned:
        return

    await user_repository.add_role(admin_user, admin_role)
    logger.info("Assigned administrator role to superuser")


async def refresh_api_metadata(api_admin_service: ApiAdminService) -> None:
    await ensure_database_connection()
    await api_admin_service.refresh_api_catalog(build_api_catalog_route_definitions())
    logger.info("API metadata refreshed")


async def sync_default_role_permissions(role_repository: RoleRepository, api_repository: ApiRepository) -> None:
    await ensure_database_connection()
    built_in_roles = {
        "管理员": await role_repository.get_by_name("管理员"),
        "普通用户": await role_repository.get_by_name("普通用户"),
    }
    all_api_ids = await api_repository.list_all_ids()

    for role_name, role in built_in_roles.items():
        if not role:
            continue

        updated_fields: list[str] = []
        current_menu_paths = list(role.menu_paths or [])
        current_api_ids = [int(api_id) for api_id in (role.api_ids or [])]

        if not current_menu_paths:
            role.menu_paths = get_default_role_menu_paths(role_name)
            updated_fields.append("menu_paths")
        elif role_name == "管理员":
            # LLM Guardian 1.2：管理员角色幂等补齐仪表盘叶子（超管菜单渲染不受影响，此处保障被赋该角色的普通超管标记用户）
            if "/" not in current_menu_paths:
                role.menu_paths = sorted(set(current_menu_paths) | {"/"})
                updated_fields.append("menu_paths")
        elif role_name == "普通用户":
            # 存量角色幂等补齐安全模块菜单（LLM Guardian 1.0 用户级核心功能）
            missing = [path for path in SAFETY_MODULE_MENU_PATHS if path not in current_menu_paths]
            # LLM Guardian 1.2：工作台迁入系统管理（改系统概览），普通用户首页切换为仪表盘
            migrated = [path for path in current_menu_paths if path != "/dashboard"]
            if "/" not in migrated:
                migrated.insert(0, "/")
            next_paths = migrated + missing
            if next_paths != current_menu_paths:
                role.menu_paths = next_paths
                updated_fields.append("menu_paths")

        if role_name == "管理员" and not current_api_ids:
            role.api_ids = all_api_ids
            updated_fields.append("api_ids")

        if role_name == "普通用户" and role.api_ids is None:
            role.api_ids = []
            updated_fields.append("api_ids")

        if updated_fields:
            updated_fields.append("updated_at")
            await role_repository.save_update_fields(role, updated_fields)
            logger.info(f"Initialized default role permissions: {role_name}")


async def seed_base_data(container: Container) -> None:
    """Composition root: resolve dependencies once, distribute to init_* functions."""
    await ensure_database_connection()
    await init_roles(container.role_repository())
    await init_superuser(container.user_repository(), container.password_policy_service())
    await init_user_roles(container.user_repository(), container.role_repository())
