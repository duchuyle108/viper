from __future__ import annotations

from app.process_types.basic_water_tank import BasicWaterTankHandler
from app.process_types.base import ProcessHandler


_REGISTRY: dict[str, ProcessHandler] = {
    "basic_water_tank": BasicWaterTankHandler(),
}


def get_process_handler(process_type: str) -> ProcessHandler:
    try:
        return _REGISTRY[process_type]
    except KeyError as exc:
        known = ", ".join(sorted(_REGISTRY))
        raise ValueError(f"Unknown process type {process_type!r}. Known types: {known}") from exc
