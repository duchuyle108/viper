from __future__ import annotations

from copy import deepcopy
from typing import Any

from common.config import ConfigManager, require_object, require_string


def _validate_immutable_config(config: dict[str, Any]) -> dict[str, Any]:
    require_string(config, "component_type", "IMMUTABLE_CONFIG_JSON")
    require_string(config, "component_name", "IMMUTABLE_CONFIG_JSON")
    require_string(config, "process_class", "IMMUTABLE_CONFIG_JSON")
    return config


def _validate_runtime_config(config: dict[str, Any]) -> dict[str, Any]:
    common_cfg = require_object(config.get("common"), "RUNTIME_CONFIG_JSON.common")
    require_string(common_cfg, "log_level", "RUNTIME_CONFIG_JSON.common")

    process_cfg = require_object(config.get("process"), "RUNTIME_CONFIG_JSON.process")
    require_string(process_cfg, "name", "RUNTIME_CONFIG_JSON.process")
    require_object(process_cfg.get("state"), "RUNTIME_CONFIG_JSON.process.state")
    require_object(process_cfg.get("actuators"), "RUNTIME_CONFIG_JSON.process.actuators")
    require_object(process_cfg.get("dynamic_params"), "RUNTIME_CONFIG_JSON.process.dynamic_params")

    modbus_cfg = require_object(config.get("modbus"), "RUNTIME_CONFIG_JSON.modbus")
    if "host" in modbus_cfg:
        require_string(modbus_cfg, "host", "RUNTIME_CONFIG_JSON.modbus")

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
PROCESS_CLASS = IMMUTABLE_CONFIG["process_class"]

LOG_LEVEL = require_string(COMMON_CONFIG, "log_level", "RUNTIME_CONFIG_JSON.common")


def get_immutable_config() -> dict[str, Any]:
    return CONFIG_MANAGER.get_immutable()


def get_component_type() -> str:
    return COMPONENT_TYPE


def get_component_name() -> str:
    return COMPONENT_NAME


def get_runtime_config() -> dict[str, Any]:
    return CONFIG_MANAGER.get_runtime()


def get_runtime_defaults() -> dict[str, Any]:
    return CONFIG_MANAGER.get_runtime_defaults()


def get_runtime_overrides() -> dict[str, Any]:
    return CONFIG_MANAGER.get_runtime_overrides()


def get_runtime_config_file_path() -> str:
    return CONFIG_MANAGER.get_runtime_file_path()


def get_process_class_spec() -> str:
    return PROCESS_CLASS


def get_process_init_config() -> dict[str, Any]:
    return deepcopy(CONFIG_MANAGER.get_runtime()["process"])


def get_modbus_config() -> dict[str, Any]:
    return deepcopy(CONFIG_MANAGER.get_runtime()["modbus"])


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
