from fastapi import APIRouter, Depends

from app.core.dependency import require_permission

from .api_keys import api_keys_router
from .apis import apis_router
from .auditlog import auditlog_router
from .base import base_router
from .dashboard import dashboard_router
from .proxies import proxies_router
from .roles import roles_router
from .safety_models import safety_models_router
from .safety_rules import safety_rules_router
from .system_settings import system_settings_router
from .users import users_router

from .upload import upload_router

v1_router = APIRouter()

v1_router.include_router(base_router, prefix="/base")
v1_router.include_router(users_router, prefix="/user", dependencies=[Depends(require_permission)])
v1_router.include_router(roles_router, prefix="/role", dependencies=[Depends(require_permission)])
v1_router.include_router(apis_router, prefix="/api", dependencies=[Depends(require_permission)])
v1_router.include_router(auditlog_router, prefix="/auditlog", dependencies=[Depends(require_permission)])

# 安全模块（用户级实体，登录即可访问，数据按用户隔离）
v1_router.include_router(proxies_router, prefix="/proxies")
v1_router.include_router(api_keys_router, prefix="/api_keys")
v1_router.include_router(safety_rules_router, prefix="/safety_rules")
v1_router.include_router(safety_models_router, prefix="/safety_models")

# 业务仪表盘（用户级统计数据，登录即可访问，数据按用户隔离）
v1_router.include_router(dashboard_router, prefix="/dashboard")

v1_router.include_router(upload_router, prefix="/upload", dependencies=[Depends(require_permission)])
v1_router.include_router(system_settings_router, prefix="/system_settings")
