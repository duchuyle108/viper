from typing import Any, Callable

from common.logging import set_component_log_level
from common.mgmt_api import MgmtProvider

from app.core.config import (
    get_component_name,
    get_component_type,
    get_immutable_config,
    get_log_level,
    get_web_host,
    get_web_port,
    get_runtime_config,
    get_runtime_config_file_path,
    get_runtime_defaults,
    get_runtime_overrides,
    merge_runtime_config_updates,
    reset_runtime_to_defaults,
)


class HmiMgmtProvider(MgmtProvider):
    component_name = "hmi"
    component_version = "1.0.0"

    def __init__(self, process_snapshot_fn: Callable[[], list[dict[str, Any]]]) -> None:
        self.component_name = get_component_name()
        self.process_snapshot_fn = process_snapshot_fn

    # GET /info/status
    def status(self) -> dict[str, Any]:
        processes = self.process_snapshot_fn()
        online_count = sum(1 for process in processes if process.get("online"))
        return {
            "status": "ok",
            "component": get_component_type(),
            "component_name": self.component_name,
            "web": {
                "host": get_web_host(),
                "port": get_web_port(),
            },
            "process_count": len(processes),
            "online_process_count": online_count,
            "offline_process_count": len(processes) - online_count,
            "processes": processes,
        }

    # GET /info
    def get_info(self) -> dict[str, Any]:
        return {
            **super().get_info(),
            "immutable_config": get_immutable_config(),
        }

    # GET /config
    def get_common_config(self) -> dict[str, Any]:
        return {
            "immutable": get_immutable_config(),
            "runtime": get_runtime_config(),
            "runtime_defaults": get_runtime_defaults(),
            "runtime_overrides": get_runtime_overrides(),
            "meta": {
                "update_policy": "live-update",
                "runtime_config_file_path": get_runtime_config_file_path(),
                "runtime_paths": [
                    "common.log_level",
                    "dynamic.poll_interval_seconds",
                    "dynamic.lambda_per_min",
                    "processes",
                ],
            },
        }

    # PATCH /config
    def update_common_config(self, updates: dict[str, Any]) -> dict[str, Any]:
        next_runtime = merge_runtime_config_updates(updates)
        set_component_log_level(self.component_name, get_log_level())
        return {
            "updated": True,
            "immutable": get_immutable_config(),
            "runtime": next_runtime,
            "runtime_defaults": get_runtime_defaults(),
            "runtime_overrides": get_runtime_overrides(),
            "meta": {
                "update_policy": "live-update",
                "runtime_config_file_path": get_runtime_config_file_path(),
            },
        }

    # POST /config/reset
    def reset_common_config(self) -> dict[str, Any]:
        next_runtime = reset_runtime_to_defaults()
        set_component_log_level(self.component_name, get_log_level())
        return {
            "reset": True,
            "immutable": get_immutable_config(),
            "runtime": next_runtime,
            "runtime_defaults": get_runtime_defaults(),
            "runtime_overrides": get_runtime_overrides(),
            "meta": {
                "update_policy": "live-update",
                "runtime_config_file_path": get_runtime_config_file_path(),
            },
        }
