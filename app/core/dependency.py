"""FastAPI auth/permission dependencies.

Resolved lazily at request time from ``app.state.container`` (set by
``create_app``), so this module has no import-time coupling to any container
instance and every runtime keeps its own container lifecycle.
"""

from __future__ import annotations

from fastapi import Request

from app.models import User

__all__ = ["get_current_user", "require_permission"]


async def get_current_user(request: Request) -> User:
    """Authenticate the request and return the current user."""
    return await request.app.state.container.auth_control().is_authed(request)


async def require_permission(request: Request) -> None:
    """Authenticate and enforce API permission for the request."""
    await request.app.state.container.permission_control().has_permission(request)
