from __future__ import annotations

from typing import Any, Callable

from common.logging import set_component_log_level
from common.mgmt_api import MgmtProvider

from app.core.config import (
    get_component_name,
    get_component_type,
    get_immutable_config,
    get_log_level,
    get_runtime_config,
    get_runtime_config_file_path,
    get_runtime_defaults,
    get_runtime_overrides,
    merge_runtime_config_updates,
    reset_runtime_to_defaults,
)


class EwSMgmtProvider(MgmtProvider):
    component_name = "ews"
    component_version = "1.0.0"

    def __init__(self, status_snapshot_fn: Callable[[], dict[str, Any]]) -> None:
        self.component_name = get_component_name()
        self.status_snapshot_fn = status_snapshot_fn

    # GET /info/status
    def status(self) -> dict[str, Any]:
        return {
            "status": "ok",
            "component": get_component_type(),
            "component_name": self.component_name,
            **self.status_snapshot_fn(),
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
