from fastapi import APIRouter

from .safety_models import router

safety_models_router = APIRouter()
safety_models_router.include_router(router, tags=["安全规则"])

__all__ = ["safety_models_router"]
