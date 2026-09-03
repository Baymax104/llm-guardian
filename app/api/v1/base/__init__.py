from fastapi import APIRouter

from .auth import router as auth_router
from .meta import router as meta_router
from .profile import router as profile_router

base_router = APIRouter()
base_router.include_router(auth_router, tags=["基础模块"])
base_router.include_router(meta_router, tags=["基础模块"])
base_router.include_router(profile_router, tags=["基础模块"])

__all__ = ["base_router"]
