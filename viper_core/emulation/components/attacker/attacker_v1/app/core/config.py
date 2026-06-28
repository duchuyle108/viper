from copy import deepcopy
from typing import Any

from common.config import (
    ConfigManager,
    require_int,
    require_list_of_strings,
    require_object,
    require_optional_int_or_blank,
    require_string,
)


def _validate_immutable_config(config: dict[str, Any]) -> dict[str, Any]:
    require_string(config, "component_type", "IMMUTABLE_CONFIG_JSON")
    require_string(config, "component_name", "IMMUTABLE_CONFIG_JSON")
    require_list_of_strings(config, "target_scan_network", "IMMUTABLE_CONFIG_JSON")
    return config



def _validate_runtime_config(config: dict[str, Any]) -> dict[str, Any]:
    common_cfg = require_object(config.get("common"), "RUNTIME_CONFIG_JSON.common")
    require_string(common_cfg, "log_level", "RUNTIME_CONFIG_JSON.common")

    agent_cfg = require_object(config.get("agent"), "RUNTIME_CONFIG_JSON.agent")
    strategy = require_string(agent_cfg, "attacker_strategy", "RUNTIME_CONFIG_JSON.agent")
    if strategy not in {"manual", "random"}:
        raise ValueError("RUNTIME_CONFIG_JSON.agent.attacker_strategy must be manual or random")
    require_optional_int_or_blank(agent_cfg, "stealth_level", "RUNTIME_CONFIG_JSON.agent")
    require_int(agent_cfg, "action_timeout_seconds", "RUNTIME_CONFIG_JSON.agent")

    supervisory_hosts = require_object(config.get("supervisory_hosts"), "RUNTIME_CONFIG_JSON.supervisory_hosts")
    for host_id, host_cfg in supervisory_hosts.items():
        host_obj = require_object(host_cfg, f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
        host_type = require_string(host_obj, "type", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
        require_string(host_obj, "ip", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
        if host_type == "hmi":
            require_int(host_obj, "http_port", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_string(host_obj, "http_username", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_string(host_obj, "http_password", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_list_of_strings(host_obj, "processes", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
        elif host_type == "ews":
            require_int(host_obj, "ssh_port", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_string(host_obj, "ssh_username", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_string(host_obj, "ssh_password", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_int(host_obj, "telnet_port", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_string(host_obj, "telnet_username", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_string(host_obj, "telnet_password", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_int(host_obj, "smb_port", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
            require_list_of_strings(host_obj, "processes", f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}")
        else:
            raise ValueError(
                f"RUNTIME_CONFIG_JSON.supervisory_hosts.{host_id}.type must be hmi or ews"
            )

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
AGENT_CONFIG = deepcopy(RUNTIME_CONFIG["agent"])

COMPONENT_TYPE = IMMUTABLE_CONFIG["component_type"]
COMPONENT_NAME = IMMUTABLE_CONFIG["component_name"]
TARGET_SCAN_NETWORKS = list(IMMUTABLE_CONFIG["target_scan_network"])

LOG_LEVEL = require_string(COMMON_CONFIG, "log_level", "RUNTIME_CONFIG_JSON.common")
ATTACKER_STRATEGY = require_string(AGENT_CONFIG, "attacker_strategy", "RUNTIME_CONFIG_JSON.agent")
ATTACKER_STEALTH_LEVEL = require_optional_int_or_blank(AGENT_CONFIG, "stealth_level", "RUNTIME_CONFIG_JSON.agent")
ACTION_TIMEOUT_SECONDS = require_int(AGENT_CONFIG, "action_timeout_seconds", "RUNTIME_CONFIG_JSON.agent")

# Internal implementation constants stay in code unless they are promoted into the
# container config contract.
CREDS_DIR = "/app/app/data/creds"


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



def get_log_level() -> str:
    return LOG_LEVEL



def _sync_runtime_globals() -> None:
    global LOG_LEVEL, ATTACKER_STRATEGY, ATTACKER_STEALTH_LEVEL, ACTION_TIMEOUT_SECONDS
    global RUNTIME_CONFIG, COMMON_CONFIG, AGENT_CONFIG

    RUNTIME_CONFIG = CONFIG_MANAGER.get_runtime()
    COMMON_CONFIG = deepcopy(RUNTIME_CONFIG["common"])
    AGENT_CONFIG = deepcopy(RUNTIME_CONFIG["agent"])

    LOG_LEVEL = require_string(COMMON_CONFIG, "log_level", "RUNTIME_CONFIG_JSON.common")
    ATTACKER_STRATEGY = require_string(AGENT_CONFIG, "attacker_strategy", "RUNTIME_CONFIG_JSON.agent")
    ATTACKER_STEALTH_LEVEL = require_optional_int_or_blank(AGENT_CONFIG, "stealth_level", "RUNTIME_CONFIG_JSON.agent")
    ACTION_TIMEOUT_SECONDS = require_int(AGENT_CONFIG, "action_timeout_seconds", "RUNTIME_CONFIG_JSON.agent")



def apply_runtime_config(next_runtime_config: dict[str, Any]) -> None:
    CONFIG_MANAGER.replace_runtime(next_runtime_config)
    _sync_runtime_globals()



def merge_runtime_config_updates(updates: dict[str, Any]) -> dict[str, Any]:
    CONFIG_MANAGER.update_runtime(updates)
    _sync_runtime_globals()
    return get_runtime_config()


def reset_runtime_to_defaults() -> dict[str, Any]:
    CONFIG_MANAGER.reset_runtime_to_defaults()
    _sync_runtime_globals()
    return get_runtime_config()
