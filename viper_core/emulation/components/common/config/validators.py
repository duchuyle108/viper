from typing import Any


def require_object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    return value



def require_string(config: dict[str, Any], key: str, config_name: str) -> str:
    value = config.get(key)
    if not isinstance(value, str) or value == "":
        raise ValueError(f"{config_name}.{key} must be a non-empty string")
    return value



def require_list_of_strings(config: dict[str, Any], key: str, config_name: str) -> list[str]:
    value = config.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ValueError(f"{config_name}.{key} must be a list of non-empty strings")
    return list(value)



def require_int(config: dict[str, Any], key: str, config_name: str) -> int:
    value = config.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{config_name}.{key} must be an integer")
    return value



def require_optional_int_or_blank(config: dict[str, Any], key: str, config_name: str) -> int | None:
    value = config.get(key)
    if value in {"", None}:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{config_name}.{key} must be an integer, empty string, or null")
    return value
