from typing import Any

from fastapi import APIRouter, HTTPException

from ..provider import MgmtProvider
from ..schemas import UpdateConfigRequest


def create_config_router(provider: MgmtProvider) -> APIRouter:
    router = APIRouter()

    @router.get("/config")
    def get_config() -> dict[str, Any]:
        return provider.get_common_config()

    @router.patch("/config")
    def update_config(payload: UpdateConfigRequest) -> dict[str, Any]:
        try:
            return provider.update_common_config(payload.updates)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/config/reset")
    def reset_config() -> dict[str, Any]:
        try:
            return provider.reset_common_config()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
