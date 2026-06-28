from copy import deepcopy
from typing import Any

from common.config import ConfigManager, require_object, require_string


def _require_number(config: dict[str, Any], key: str, config_name: str) -> float:
    value = config.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{config_name}.{key} must be a number")
    return float(value)


def _validate_optional_int(process_cfg: dict[str, Any], key: str, config_name: str) -> None:
    value = process_cfg.get(key)
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{config_name}.{key} must be an integer")


def _validate_optional_string(process_cfg: dict[str, Any], key: str, config_name: str) -> None:
    value = process_cfg.get(key)
    if value is None:
        return
    if not isinstance(value, str) or value == "":
        raise ValueError(f"{config_name}.{key} must be a non-empty string")


def _validate_immutable_config(config: dict[str, Any]) -> dict[str, Any]:
    require_string(config, "component_type", "IMMUTABLE_CONFIG_JSON")
    require_string(config, "component_name", "IMMUTABLE_CONFIG_JSON")
    return config


def _validate_runtime_config(config: dict[str, Any]) -> dict[str, Any]:
    common_cfg = require_object(config.get("common"), "RUNTIME_CONFIG_JSON.common")
    require_string(common_cfg, "log_level", "RUNTIME_CONFIG_JSON.common")

    dynamic_cfg = require_object(config.get("dynamic"), "RUNTIME_CONFIG_JSON.dynamic")
    lambda_per_min = _require_number(dynamic_cfg, "lambda_per_min", "RUNTIME_CONFIG_JSON.dynamic")
    if lambda_per_min < 0:
        raise ValueError("RUNTIME_CONFIG_JSON.dynamic.lambda_per_min must be >= 0")

    processes = config.get("processes")
    if not isinstance(processes, list):
        raise ValueError("RUNTIME_CONFIG_JSON.processes must be a list")

    for index, process_cfg in enumerate(processes):
        if not isinstance(process_cfg, dict):
            raise ValueError(f"RUNTIME_CONFIG_JSON.processes[{index}] must be an object")
        prefix = f"RUNTIME_CONFIG_JSON.processes[{index}]"
        require_string(process_cfg, "name", prefix)
        require_string(process_cfg, "type", prefix)
        require_string(process_cfg, "plc_ip", prefix)
        _validate_optional_int(process_cfg, "plc_web_port", prefix)
        _validate_optional_int(process_cfg, "plc_modbus_port", prefix)
        _validate_optional_int(process_cfg, "plc_device_id", prefix)
        _validate_optional_int(process_cfg, "web_request_timeout", prefix)
        _validate_optional_int(process_cfg, "pseudo_upload_timeout", prefix)
        _validate_optional_string(process_cfg, "plc_username", prefix)
        _validate_optional_string(process_cfg, "plc_password", prefix)

    return config


CONFIG_MANAGER = ConfigManager(
    immutable_env_var="IMMUTABLE_CONFIG_JSON",
    runtime_env_var="RUNTIME_CONFIG_JSON",
    validate_immutable=_validate_immutable_config,
    validate_runtime=_validate_runtime_config,
)

IMMUTABLE_CONFIG = CONFIG_MANAGER.get_immutable()
RUNTIME_CONFIG = CONFIG_MANAGER.get_runtime()
COMMON_CONFIG = deepcopy(RUNTIME_CONFIG["common"])
COMPONENT_TYPE = IMMUTABLE_CONFIG["component_type"]
COMPONENT_NAME = IMMUTABLE_CONFIG["component_name"]
LOG_LEVEL = require_string(COMMON_CONFIG, "log_level", "RUNTIME_CONFIG_JSON.common")


def get_component_type() -> str:
    return COMPONENT_TYPE


def get_component_name() -> str:
    return COMPONENT_NAME


def get_immutable_config() -> dict[str, Any]:
    return CONFIG_MANAGER.get_immutable()


def get_runtime_config() -> dict[str, Any]:
    return CONFIG_MANAGER.get_runtime()


def get_runtime_defaults() -> dict[str, Any]:
    return CONFIG_MANAGER.get_runtime_defaults()


def get_runtime_overrides() -> dict[str, Any]:
    return CONFIG_MANAGER.get_runtime_overrides()


def get_runtime_config_file_path() -> str:
    return CONFIG_MANAGER.get_runtime_file_path()


def get_dynamic_config() -> dict[str, Any]:
    return deepcopy(CONFIG_MANAGER.get_runtime()["dynamic"])


def get_process_configs() -> list[dict[str, Any]]:
    return deepcopy(CONFIG_MANAGER.get_runtime()["processes"])


def get_lambda_per_min() -> float:
    return float(get_dynamic_config()["lambda_per_min"])


def get_log_level() -> str:
    return LOG_LEVEL


def _sync_runtime_globals() -> None:
    global RUNTIME_CONFIG, COMMON_CONFIG, LOG_LEVEL

    RUNTIME_CONFIG = CONFIG_MANAGER.get_runtime()
    COMMON_CONFIG = deepcopy(RUNTIME_CONFIG["common"])
    LOG_LEVEL = require_string(COMMON_CONFIG, "log_level", "RUNTIME_CONFIG_JSON.common")


def merge_runtime_config_updates(updates: dict[str, Any]) -> dict[str, Any]:
    CONFIG_MANAGER.update_runtime(updates)
    _sync_runtime_globals()
    return get_runtime_config()


def reset_runtime_to_defaults() -> dict[str, Any]:
    CONFIG_MANAGER.reset_runtime_to_defaults()
    _sync_runtime_globals()
    return get_runtime_config()
