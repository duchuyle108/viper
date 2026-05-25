from pathlib import Path
import json
from typing import Any


PLCS_FILE = Path("/home/engineer/.config/openplc/plcs.json")


def load_plcs() -> list[dict[str, Any]]:
    if not PLCS_FILE.exists():
        raise SystemExit(f"PLC inventory not found: {PLCS_FILE}")

    with PLCS_FILE.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    if not isinstance(data, list):
        raise SystemExit("PLC inventory must be a JSON array")

    return data


def get_plc(index_text: str) -> tuple[int, dict[str, Any]]:
    plcs = load_plcs()

    try:
        index = int(index_text)
    except ValueError:
        raise SystemExit(f"PLC id must be an integer: {index_text}")

    if index < 0 or index >= len(plcs):
        raise SystemExit(
            f"PLC id {index} out of range. "
            f"Valid range: 0..{len(plcs) - 1}"
        )

    return index, plcs[index]