from typing import Any

from fastapi import APIRouter

from ..provider import MgmtProvider


def create_info_router(provider: MgmtProvider) -> APIRouter:
    router = APIRouter()

    @router.get("/info")
    def info() -> dict[str, Any]:
        return provider.get_info()

    @router.get("/info/health")
    def health() -> dict[str, Any]:
        return provider.health()

    @router.get("/info/status")
    def status() -> dict[str, Any]:
        return provider.status()

    @router.get("/info/capabilities")
    def capabilities() -> dict[str, Any]:
        return provider.get_capabilities()

    return router
