from typing import Any

from fastapi import APIRouter, HTTPException

from ..provider import FeatureNotSupportedError, MgmtProvider
from ..schemas import AgentActRequest


def create_agent_router(provider: MgmtProvider) -> APIRouter | None:
    if not provider.has_agent_api():
        return None

    router = APIRouter()

    @router.get("/agent/config")
    def agent_config() -> dict[str, Any]:
        try:
            return provider.get_agent_config()
        except FeatureNotSupportedError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/agent/status")
    def agent_status() -> dict[str, Any]:
        try:
            return provider.get_agent_status()
        except FeatureNotSupportedError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/agent/act")
    def agent_act(payload: AgentActRequest) -> dict[str, Any]:
        try:
            return provider.act_on_agent(action=payload.action, params=payload.params)
        except FeatureNotSupportedError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    return router
