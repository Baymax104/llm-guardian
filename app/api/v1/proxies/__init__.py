from fastapi import APIRouter

from .proxies import router

proxies_router = APIRouter()
proxies_router.include_router(router, tags=["模型代理"])

__all__ = ["proxies_router"]
