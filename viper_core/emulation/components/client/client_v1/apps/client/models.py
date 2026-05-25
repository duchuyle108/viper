from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Host:
    id: str
    type: str
    ip: str
    ports: dict[str, int]
    weight: float
    username: str | None = None
    password: str | None = None
    plc_count: int = 1


@dataclass(frozen=True)
class RandomnessConfig:
    seed: int | None
    lambda_per_minute: float
    min_actions_per_turn: int
    max_actions_per_turn: int


@dataclass(frozen=True)
class ClientConfig:
    client_id: str
    hosts: list[Host]
    randomness: RandomnessConfig


@dataclass(frozen=True)
class ActionResult:
    action: str
    target_id: str
    target_type: str
    ok: bool
    detail: str = ""


def require_str(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Missing or invalid string field: {key}")
    return value