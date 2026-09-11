"""Dependency injection container for repositories and services.

The container class is intentionally free of a module-level instance: each
runtime (server ``create_app()``, CLI commands, test modules) instantiates
its own ``Container()`` so lifecycles stay isolated. Wiring is declared on
the class via ``wiring_config`` and executed explicitly by the server
runtime only (``container.wire()`` in ``create_app``).
"""

from __future__ import annotations

from dependency_injector import containers, providers

from app.core.auth import AuthControl, PermissionControl
from app.core.db_runtime import init_database_runtime
from app.repositories.api_key_repository import ApiKeyRepository
from app.repositories.api_repository import ApiRepository
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.call_log_repository import CallLogRepository
from app.repositories.proxy_repository import ProxyRepository
from app.repositories.rate_limit_repository import RateLimitRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.safety_model_repository import SafetyModelRepository
from app.repositories.safety_rule_repository import SafetyRuleRepository
from app.repositories.system_setting_repository import SystemSettingRepository
from app.repositories.user_repository import UserRepository
from app.schemas.runtime_config import RuntimeConfig
from app.services.admin_permission_service import AdminPermissionService
from app.services.api_admin_service import ApiAdminService
from app.services.api_key_service import ApiKeyService
from app.services.audit_log_service import AuditLogService
from app.services.auth_service import AuthService
from app.services.dashboard_service import DashboardService
from app.services.overview_service import OverviewService
from app.services.password_service import PasswordPolicyService
from app.services.proxy_admin_service import ProxyAdminService
from app.services.proxy_gateway_service import ProxyGatewayService
from app.services.role_admin_service import RoleAdminService
from app.services.safety_model_service import SafetyModelService
from app.services.safety_review_service import SafetyReviewService
from app.services.safety_rule_service import SafetyRuleService
from app.services.system_setting_service import SystemSettingService
from app.services.upload_service import UploadService
from app.services.user_admin_service import UserAdminService


class Container(containers.DeclarativeContainer):
    """Application-wide providers. All wired as singletons to keep instance
    identity stable within one container (per runtime lifecycle)."""

    # Wiring targets: route modules using Provide[...] markers. Must point to
    # the exact .py submodule (``modules=`` does not recurse into packages).
    # Executed only when the server runtime calls ``container.wire()``
    # (auto_wire=False so CLI/test container instantiations never re-patch
    # the same modules).
    wiring_config = containers.WiringConfiguration(
        modules=[
            "app.api.v1.api_keys.api_keys",
            "app.api.v1.apis.apis",
            "app.api.v1.auditlog.auditlog",
            "app.api.v1.dashboard.dashboard",
            "app.api.v1.proxies.proxies",
            "app.api.v1.roles.roles",
            "app.api.v1.safety_models.safety_models",
            "app.api.v1.safety_rules.safety_rules",
            "app.api.v1.system_settings.system_settings",
            "app.api.v1.upload.upload",
            "app.api.v1.users.users",
            "app.api.v1.base.auth",
            "app.api.v1.base.meta",
            "app.api.v1.base.profile",
            "app.api.proxy_gateway",
        ],
        auto_wire=False,
    )

    # Runtime configuration aggregate: starts with factory defaults and is
    # populated from the database by the application lifespan.
    runtime_config = providers.Singleton(RuntimeConfig)

    # Container-managed Tortoise lifecycle (eager resource): initialized by
    # ``await container.init_resources()`` in the server lifespan / CLI
    # command wrapper, shut down via ``shutdown_resources()``.
    db_runtime = providers.Resource(init_database_runtime)

    # Repositories
    user_repository = providers.Singleton(UserRepository)
    role_repository = providers.Singleton(RoleRepository)
    api_repository = providers.Singleton(ApiRepository)
    system_setting_repository = providers.Singleton(SystemSettingRepository)
    audit_log_repository = providers.Singleton(AuditLogRepository)
    rate_limit_repository = providers.Singleton(RateLimitRepository)
    call_log_repository = providers.Singleton(CallLogRepository)
    proxy_repository = providers.Singleton(ProxyRepository)
    api_key_repository = providers.Singleton(ApiKeyRepository)
    safety_rule_repository = providers.Singleton(SafetyRuleRepository)
    safety_model_repository = providers.Singleton(SafetyModelRepository)

    # Auth / permission controls
    auth_control = providers.Singleton(
        AuthControl,
        runtime_config=runtime_config,
        user_repository=user_repository,
        rate_limit_repository=rate_limit_repository,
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
    password_policy_service = providers.Singleton(
        PasswordPolicyService,
        runtime_config=runtime_config,
    )
    auth_service = providers.Singleton(
        AuthService,
        user_repository=user_repository,
        role_repository=role_repository,
        api_repository=api_repository,
        password_policy_service=password_policy_service,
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
        password_policy_service=password_policy_service,
    )
    system_setting_service = providers.Singleton(
        SystemSettingService,
        system_setting_repository=system_setting_repository,
        runtime_config=runtime_config,
        rate_limit_repository=rate_limit_repository,
    )
    upload_service = providers.Singleton(
        UploadService,
        system_setting_service=system_setting_service,
    )
    audit_log_service = providers.Singleton(
        AuditLogService,
        audit_log_repository=audit_log_repository,
    )
    overview_service = providers.Singleton(
        OverviewService,
        user_repository=user_repository,
        role_repository=role_repository,
        api_repository=api_repository,
        audit_log_repository=audit_log_repository,
        runtime_config=runtime_config,
    )

    # Safety module services (user-scoped entities)
    safety_review_service = providers.Singleton(SafetyReviewService)
    proxy_admin_service = providers.Singleton(
        ProxyAdminService,
        proxy_repository=proxy_repository,
        safety_rule_repository=safety_rule_repository,
    )
    api_key_service = providers.Singleton(
        ApiKeyService,
        api_key_repository=api_key_repository,
    )
    safety_rule_service = providers.Singleton(
        SafetyRuleService,
        safety_rule_repository=safety_rule_repository,
        safety_model_repository=safety_model_repository,
        proxy_repository=proxy_repository,
    )
    safety_model_service = providers.Singleton(
        SafetyModelService,
        safety_model_repository=safety_model_repository,
        safety_rule_repository=safety_rule_repository,
    )
    proxy_gateway_service = providers.Singleton(
        ProxyGatewayService,
        api_key_repository=api_key_repository,
        proxy_repository=proxy_repository,
        safety_model_repository=safety_model_repository,
        safety_review_service=safety_review_service,
        call_log_repository=call_log_repository,
    )

    # Business dashboard
    dashboard_service = providers.Singleton(
        DashboardService,
        call_log_repository=call_log_repository,
    )
