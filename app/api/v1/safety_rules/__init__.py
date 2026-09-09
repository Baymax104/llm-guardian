from fastapi import APIRouter

from .safety_rules import router

safety_rules_router = APIRouter()
safety_rules_router.include_router(router, tags=["安全规则"])

__all__ = ["safety_rules_router"]
