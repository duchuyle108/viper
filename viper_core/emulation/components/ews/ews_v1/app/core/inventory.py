from __future__ import annotations

from typing import Any

from app.core.config import get_process_configs
from app.core.process_registry import get_process_handler


def build_plc_inventory() -> list[dict[str, Any]]:
    inventory: list[dict[str, Any]] = []
    for process_cfg in get_process_configs():
        handler = get_process_handler(process_cfg["type"])
        inventory.append(handler.build_plc_inventory(process_cfg))
    return inventory
