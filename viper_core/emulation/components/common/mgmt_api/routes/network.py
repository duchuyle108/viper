from typing import Any

from fastapi import APIRouter, HTTPException

from ..provider import MgmtProvider
from ..schemas import SetInterfaceIpRequest


def create_network_router(provider: MgmtProvider) -> APIRouter:
    router = APIRouter()

    @router.get("/network/interfaces")
    def network_interfaces() -> dict[str, Any]:
        try:
            return provider.get_interfaces()
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @router.post("/network/interface-ip")
    def set_interface_ip(payload: SetInterfaceIpRequest) -> dict[str, Any]:
        try:
            return provider.set_interface_ip(interface=payload.interface, cidr=payload.cidr)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    return router
