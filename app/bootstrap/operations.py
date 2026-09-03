"""Bootstrap command orchestration.

Each command runs inside ``run_with_database_context``, which owns the
per-command container lifecycle and drives its eager resources (Tortoise)
via ``init_resources`` / ``shutdown_resources``.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from app.bootstrap.seeding import (
    bootstrap_database,
    refresh_api_metadata,
    seed_base_data,
    sync_default_role_permissions,
)
from app.core.container import Container


AsyncOperation = Callable[[Container], Awaitable[None]]


async def run_with_database_context(operation: AsyncOperation) -> None:
    """Run a command inside a dedicated container with its DB resource alive.

    The container is created here (never shared with the server or tests);
    commands receive it as an explicit argument.
    """
    container = Container()
    await container.init_resources()
    try:
        await operation(container)
    finally:
        await container.shutdown_resources()


async def seed_application_data(container: Container) -> None:
    await seed_base_data(container)
    await sync_default_role_permissions(container.role_repository(), container.api_repository())
    await container.system_setting_service().ensure_defaults()


async def bootstrap_application_data(container: Container) -> None:
    await seed_base_data(container)
    await refresh_api_metadata(container.api_admin_service())
    await sync_default_role_permissions(container.role_repository(), container.api_repository())
    await container.system_setting_service().ensure_defaults()


async def sync_api_metadata(container: Container) -> None:
    await refresh_api_metadata(container.api_admin_service())
