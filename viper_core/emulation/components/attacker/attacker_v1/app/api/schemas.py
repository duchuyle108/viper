from pydantic import BaseModel, Field


class ActRequest(BaseModel):
    action: str | None = None
    host_id: str | None = None
    process_id: str | None = None
    stealth_level: int | None = Field(default=None, ge=1, le=3)


class ModeRequest(BaseModel):
    strategy: str
    stealth_level: int | None = Field(default=None, ge=1, le=3)


class Status(BaseModel):
    status: str
    action: str | None = None

    started_at: str | None = None
    finished_at: str | None = None
    duration_seconds: float | None = None

    detail: str = ""
    steps: list[str] = []

    pid: int | None = None
    returncode: int | None = None

    latest_action: dict | None = None

    strategy: str | None = None
    stealth_level: int | None = None
