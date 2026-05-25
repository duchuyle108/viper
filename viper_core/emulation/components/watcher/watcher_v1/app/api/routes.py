from typing import Any, Dict

from fastapi import APIRouter, HTTPException

from app.common.errors import AlreadyCollectingError, NotCollectingError, WatcherError
from app.watcher.watcher import Watcher


def create_router(watcher: Watcher) -> APIRouter:
    router = APIRouter()

    @router.get("/status")
    def status() -> Dict[str, Any]:
        return watcher.status()

    @router.post("/start-collecting")
    def start_collecting() -> Dict[str, Any]:
        try:
            return watcher.start_collecting()
        except AlreadyCollectingError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except WatcherError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/stop-collecting")
    def stop_collecting() -> Dict[str, Any]:
        try:
            return watcher.stop_collecting()
        except NotCollectingError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except WatcherError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router