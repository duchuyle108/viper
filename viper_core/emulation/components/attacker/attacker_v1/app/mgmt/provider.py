from __future__ import annotations

from typing import Any

from common.logging import set_component_log_level
from common.mgmt_api import MgmtProvider

from app.agent import get_attacker_agent
from app.core.config import (
    COMPONENT_NAME,
    get_immutable_config,
    get_log_level,
    get_runtime_config_file_path,
    get_runtime_config as get_attacker_runtime_config,
    get_runtime_defaults,
    get_runtime_overrides,
    merge_runtime_config_updates,
    reset_runtime_to_defaults,
)


class AttackerMgmtProvider(MgmtProvider):
    component_name = "attacker"
    component_version = "1.0.0"

    def __init__(self) -> None:
        self.agent = get_attacker_agent()

    def status(self) -> dict[str, Any]:
        hostname_result = self.execute_command(["hostname"], timeout_s=3)
        uptime_result = self.execute_command(["uptime"], timeout_s=3)

        return {
            "status": "ok",
            "component": self.component_name,
            "component_name": COMPONENT_NAME,
            "node": {
                "hostname": hostname_result.stdout.strip() if hostname_result.returncode == 0 else None,
                "uptime": uptime_result.stdout.strip() if uptime_result.returncode == 0 else None,
            },
            "agent": {
                "mode": self.agent.get_mode(),
                "latest_action": self.agent.latest_action.to_dict() if self.agent.latest_action is not None else None,
                "status": self.agent.get_status(),
            },
        }

    def get_capabilities(self) -> dict[str, Any]:
        capabilities = super().get_capabilities()
        capabilities["agent"] = False
        return capabilities

    def get_info(self) -> dict[str, Any]:
        return {
            **super().get_info(),
            "immutable_config": get_immutable_config(),
        }

    def get_common_config(self) -> dict[str, Any]:
        return {
            "immutable": get_immutable_config(),
            "runtime": get_attacker_runtime_config(),
            "runtime_defaults": get_runtime_defaults(),
            "runtime_overrides": get_runtime_overrides(),
            "meta": {
                "update_policy": "live-update",
                "runtime_config_file_path": get_runtime_config_file_path(),
                "runtime_paths": [
                    "common.log_level",
                    "agent.attacker_strategy",
                    "agent.stealth_level",
                    "agent.action_timeout_seconds",
                    "supervisory_hosts",
                ],
            },
        }

    def update_common_config(self, updates: dict[str, Any]) -> dict[str, Any]:
        next_runtime = merge_runtime_config_updates(updates)
        self.agent.sync_from_runtime_config()
        set_component_log_level("viper.attacker", get_log_level())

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

    def reset_common_config(self) -> dict[str, Any]:
        next_runtime = reset_runtime_to_defaults()
        self.agent.sync_from_runtime_config()
        set_component_log_level("viper.attacker", get_log_level())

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
