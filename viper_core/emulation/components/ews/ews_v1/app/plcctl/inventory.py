from typing import Any

from app.core.inventory import build_plc_inventory


def load_plcs() -> list[dict[str, Any]]:
    return build_plc_inventory()


def get_plc(name: str) -> tuple[str, dict[str, Any]]:
    plcs = load_plcs()

    for plc in plcs:
        if plc.get("name") == name:
            return name, plc

    known = ", ".join(plc.get("name", "unknown") for plc in plcs) or "(none)"
    raise SystemExit(f"Unknown process name: {name}. Known names: {known}")
