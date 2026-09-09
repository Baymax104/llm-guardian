from fastapi import APIRouter

from .api_keys import router

api_keys_router = APIRouter()
api_keys_router.include_router(router, tags=["模型代理"])

__all__ = ["api_keys_router"]
