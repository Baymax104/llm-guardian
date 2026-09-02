"""Dependency injection container for repositories and services.

All repository/service instances are created and managed here. Modules must
resolve instances from this container instead of instantiating classes or
importing module-level singletons.
"""

from __future__ import annotations

from dependency_injector import containers, providers

from app.core.auth import AuthControl, PermissionControl
from app.repositories.api_repository import ApiRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.system_setting_repository import SystemSettingRepository
from app.repositories.user_repository import UserRepository
from app.schemas.runtime_config import RuntimeConfig
from app.services.admin_permission_service import AdminPermissionService
from app.services.api_admin_service import ApiAdminService
from app.services.auth_service import AuthService
from app.services.role_admin_service import RoleAdminService
from app.services.system_setting_service import SystemSettingService
from app.services.upload_service import UploadService
from app.services.user_admin_service import UserAdminService


class Container(containers.DeclarativeContainer):
    """Application-wide providers. All wired as singletons to keep instance
    identity stable between the container, FastAPI endpoints and tests."""

    # Runtime configuration aggregate: starts with factory defaults and is
    # populated from the database by the application lifespan.
    runtime_config = providers.Singleton(RuntimeConfig)

    # Repositories
    user_repository = providers.Singleton(UserRepository)
    role_repository = providers.Singleton(RoleRepository)
    api_repository = providers.Singleton(ApiRepository)
    system_setting_repository = providers.Singleton(SystemSettingRepository)

    # Auth / permission controls
    auth_control = providers.Singleton(
        AuthControl,
        runtime_config=runtime_config,
        user_repository=user_repository,
    )
    permission_control = providers.Singleton(
        PermissionControl,
        role_repository=role_repository,
        api_repository=api_repository,
        auth_control=auth_control,
    )

    # Services (constructor injection)
    admin_permission_service = providers.Singleton(
        AdminPermissionService,
        role_repository=role_repository,
    )
    auth_service = providers.Singleton(
        AuthService,
        user_repository=user_repository,
        role_repository=role_repository,
        api_repository=api_repository,
    )
    api_admin_service = providers.Singleton(
        ApiAdminService,
        api_repository=api_repository,
    )
    role_admin_service = providers.Singleton(
        RoleAdminService,
        role_repository=role_repository,
        api_repository=api_repository,
        admin_permission_service=admin_permission_service,
    )
    user_admin_service = providers.Singleton(
        UserAdminService,
        user_repository=user_repository,
        role_repository=role_repository,
        admin_permission_service=admin_permission_service,
    )
    system_setting_service = providers.Singleton(
        SystemSettingService,
        system_setting_repository=system_setting_repository,
        runtime_config=runtime_config,
    )
    upload_service = providers.Singleton(
        UploadService,
        system_setting_service=system_setting_service,
    )


container = Container()
