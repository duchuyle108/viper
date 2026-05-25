from typing import Any, Dict, Optional

from pydantic import BaseModel


class StatusResponse(BaseModel):
    ok: bool
    running: bool
    rounds_started: int
    started_at_monotonic: Optional[float]
    config: Dict[str, Any]


class StartCollectingResponse(BaseModel):
    ok: bool
    started: bool
    round: int


class StopCollectingResponse(BaseModel):
    ok: bool
    duration_s: Optional[float]
    observation: Dict[str, Any]