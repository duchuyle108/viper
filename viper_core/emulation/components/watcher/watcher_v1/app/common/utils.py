import json
from typing import Any, Dict

from app.common.errors import InvalidTopologyError


def parse_json_object(raw: str, name: str) -> Dict[str, Any]:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise InvalidTopologyError(f"Invalid JSON in {name}: {exc}") from exc

    if not isinstance(value, dict):
        raise InvalidTopologyError(f"{name} must be a JSON object")

    return value