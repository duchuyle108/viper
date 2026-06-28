from copy import deepcopy
from typing import Any


BASIC_WATER_TANK_TAGS = {
    "level": {
        "kind": "input_register",
        "address": 100,
        "count": 1,
        "type": "int16",
        "description": "Raw tank level",
    },
    "level_pct": {
        "kind": "input_register",
        "address": 101,
        "count": 1,
        "type": "int16",
        "description": "Tank fill percentage",
    },
    "min_level": {
        "kind": "holding_register",
        "address": 1024,
        "count": 1,
        "type": "int16",
        "description": "Minimum tank threshold",
    },
    "max_level": {
        "kind": "holding_register",
        "address": 1025,
        "count": 1,
        "type": "int16",
        "description": "Maximum tank threshold",
    },
    "pump": {
        "kind": "coil",
        "address": 800,
        "count": 1,
        "type": "bool",
        "description": "Pump actuator",
    },
    "valve": {
        "kind": "coil",
        "address": 801,
        "count": 1,
        "type": "bool",
        "description": "Drain valve actuator",
    },
}


class BasicWaterTankHandler:
    process_type = "basic_water_tank"

    def build_plc_inventory(self, process_cfg: dict[str, Any]) -> dict[str, Any]:
        return {
            "name": process_cfg["name"],
            "process_type": self.process_type,
            "ip": process_cfg["plc_ip"],
            "web_port": int(process_cfg.get("plc_web_port", 8080)),
            "modbus_port": int(process_cfg.get("plc_modbus_port", 502)),
            "device_id": int(process_cfg.get("plc_device_id", 1)),
            "username": process_cfg.get("plc_username", "admin"),
            "password": process_cfg.get("plc_password", "admin"),
            "web_request_timeout": int(process_cfg.get("web_request_timeout", 10)),
            "pseudo_upload_timeout": int(process_cfg.get("pseudo_upload_timeout", 10)),
            "tags": deepcopy(BASIC_WATER_TANK_TAGS),
        }
