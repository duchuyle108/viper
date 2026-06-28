from typing import Any

from fastapi import APIRouter, HTTPException

from ..provider import MgmtProvider
from ..schemas import InterfaceSelectionRequest


def create_control_router(provider: MgmtProvider) -> APIRouter:
    router = APIRouter()

    @router.post("/control/restart")
    def restart_component() -> dict[str, Any]:
        try:
            return provider.restart_component()
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @router.post("/control/disconnect")
    def disconnect_component(payload: InterfaceSelectionRequest) -> dict[str, Any]:
        try:
            return provider.disconnect_component(payload.normalize_interfaces())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @router.post("/control/connect")
    def connect_component(payload: InterfaceSelectionRequest) -> dict[str, Any]:
        try:
            return provider.reconnect_component(payload.normalize_interfaces())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @router.post("/control/reset")
    def reset_component() -> dict[str, Any]:
        try:
            return provider.reset_component()
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    return router
