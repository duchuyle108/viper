from __future__ import annotations

from threading import RLock
from typing import Any

from common.logging import set_component_log_level
from common.mgmt_api import MgmtProvider

from app.common.config import (
    get_component_type,
    get_component_name,
    get_process_class_spec,
    get_immutable_config,
    get_log_level,
    get_runtime_config,
    get_runtime_config_file_path,
    get_runtime_defaults,
    get_runtime_overrides,
    merge_runtime_config_updates,
    reset_runtime_to_defaults,
)
from app.common.modbus_server import ModbusServer


class PhysicalProcessMgmtProvider(MgmtProvider):
    component_version = "1.0.0"

    def __init__(self, process: Any, lock: RLock, modbus_server: ModbusServer) -> None:
        self.component_name = get_component_name()
        self.process = process
        self.lock = lock
        self.modbus_server = modbus_server

    # GET /info/status
    def status(self) -> dict[str, Any]:
        with self.lock:
            return {
                "status": "ok",
                "component": get_component_type(),
                "component_name": self.component_name,
                "process_class": get_process_class_spec(),
                "process": self.process.info(),
                "modbus": {
                    "active": self.modbus_server.config.active,
                    "host": self.modbus_server.config.host,
                    "port": self.modbus_server.config.port,
                    "unit_id": self.modbus_server.config.unit_id,
                },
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
                "update_policy": "process-live-update",
                "runtime_config_file_path": get_runtime_config_file_path(),
                "runtime_paths": [
                    "common.log_level",
                    "process",
                    "modbus",
                ],
                "restart_required_paths": [
                    "modbus.active",
                    "modbus.host",
                    "modbus.port",
                    "modbus.unit_id",
                ],
            },
        }

    # PATCH /config
    def update_common_config(self, updates: dict[str, Any]) -> dict[str, Any]:
        next_runtime = merge_runtime_config_updates(updates)
        self._apply_runtime(next_runtime)

        return {
            "updated": True,
            "immutable": get_immutable_config(),
            "runtime": next_runtime,
            "runtime_defaults": get_runtime_defaults(),
            "runtime_overrides": get_runtime_overrides(),
            "meta": {
                "update_policy": "process-live-update",
                "runtime_config_file_path": get_runtime_config_file_path(),
            },
        }

    # POST /config/reset
    def reset_common_config(self) -> dict[str, Any]:
        next_runtime = reset_runtime_to_defaults()
        self._apply_runtime(next_runtime)

        return {
            "reset": True,
            "immutable": get_immutable_config(),
            "runtime": next_runtime,
            "runtime_defaults": get_runtime_defaults(),
            "runtime_overrides": get_runtime_overrides(),
            "meta": {
                "update_policy": "process-live-update",
                "runtime_config_file_path": get_runtime_config_file_path(),
            },
        }

    # POST /control/reset
    def reset_component(self) -> dict[str, Any]:
        with self.lock:
            self.process.reset()
            self.modbus_server.sync_actuators()
            self.modbus_server.update_sensors()

        return {
            "reset": True,
            "detail": "process state reset to the current runtime baseline",
        }

    def _apply_runtime(self, runtime_config: dict[str, Any]) -> None:
        process_config = runtime_config["process"]
        with self.lock:
            apply_config = getattr(self.process, "apply_runtime_config", None)
            if not callable(apply_config):
                raise ValueError("process does not support runtime config updates")
            apply_config(process_config)
            self.modbus_server.sync_actuators()
            self.modbus_server.update_sensors()

        set_component_log_level(self.component_name, get_log_level())
