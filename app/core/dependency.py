"""FastAPI 依赖别名与容器实例解析。

认证/权限控制类定义在 ``app/core/auth.py``，这里从容器解析实例并导出：
- ``auth_control`` / ``permission_control``：容器 Singleton 实例
- ``CurrentUser`` / ``RequirePermission``：绑定了实例方法的 FastAPI 依赖别名
- 模块级 repository 名字：保留既有调用点与测试 patch 目标稳定
"""

from typing import Annotated

from fastapi import Depends, Query

from app.core.auth import AuthControl, PermissionControl
from app.core.container import container
from app.models import User

__all__ = [
    "AuthControl",
    "PermissionControl",
    "auth_control",
    "permission_control",
    "CurrentUser",
    "RequirePermission",
    "get_page_params",
]

# Instances resolved from the DI container; kept as module-level attributes so
# existing call sites and patch targets remain stable.
user_repository = container.user_repository()
role_repository = container.role_repository()
api_repository = container.api_repository()
auth_control: AuthControl = container.auth_control()
permission_control: PermissionControl = container.permission_control()


async def get_page_params(
    page: int = Query(1, description="页码", ge=1),
    page_size: int = Query(10, description="每页数量", ge=1, le=100),
) -> dict[str, int]:
    """
    Pagination dependency used by list endpoints.
    :param page: Page number, starting at 1.
    :param page_size: Page size, up to 100.
    :return: Pagination parameter dictionary.
    """
    return {"page": page, "page_size": page_size}


CurrentUser = Annotated[User, Depends(auth_control.is_authed)]
RequirePermission = Depends(permission_control.has_permission)
