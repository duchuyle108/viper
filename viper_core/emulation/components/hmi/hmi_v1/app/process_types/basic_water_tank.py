from collections.abc import Mapping
from typing import Any

from pymodbus.client import ModbusTcpClient


LEVEL_ADDR = 100
LEVEL_PCT_ADDR = 101
MIN_LEVEL_ADDR = 1024
MAX_LEVEL_ADDR = 1025
PUMP_COIL_ADDR = 800
VALVE_COIL_ADDR = 801
DEVICE_ID = 1


class BasicWaterTankHandler:
    process_type = "basic_water_tank"
    template_name = "process_types/basic_water_tank_card.html"
    static_asset_prefix = "/static/process_types/basic_water_tank"
    css_files = ["/static/process_types/basic_water_tank/card.css"]
    js_files = ["/static/process_types/basic_water_tank/card.js"]

    def read_state(self, process_cfg: dict[str, Any]) -> dict[str, Any]:
        client = ModbusTcpClient(
            process_cfg["plc_ip"],
            port=process_cfg["plc_modbus_port"],
            timeout=2,
        )

        try:
            client.connect()

            level = client.read_input_registers(
                address=LEVEL_ADDR,
                count=2,
                device_id=DEVICE_ID,
            )
            parameters = client.read_holding_registers(
                address=MIN_LEVEL_ADDR,
                count=2,
                device_id=DEVICE_ID,
            )
            outputs = client.read_coils(
                address=PUMP_COIL_ADDR,
                count=2,
                device_id=DEVICE_ID,
            )

            if level.isError() or parameters.isError() or outputs.isError():
                raise RuntimeError("Modbus read failed")

            return {
                "id": process_cfg["name"],
                "name": process_cfg["name"],
                "type": self.process_type,
                "template_name": self.template_name,
                "static_asset_prefix": self.static_asset_prefix,
                "online": True,
                "level": level.registers[0],
                "level_pct": level.registers[1],
                "min_level": parameters.registers[0],
                "max_level": parameters.registers[1],
                "pump": bool(outputs.bits[0]),
                "valve": bool(outputs.bits[1]),
                "plc_ip": process_cfg["plc_ip"],
                "plc_modbus_port": process_cfg["plc_modbus_port"],
            }
        except Exception as exc:
            return {
                "id": process_cfg["name"],
                "name": process_cfg["name"],
                "type": self.process_type,
                "template_name": self.template_name,
                "static_asset_prefix": self.static_asset_prefix,
                "online": False,
                "error": str(exc),
                "plc_ip": process_cfg["plc_ip"],
                "plc_modbus_port": process_cfg["plc_modbus_port"],
            }
        finally:
            client.close()

    def parse_control_form(self, form_data: Mapping[str, Any]) -> dict[str, Any]:
        try:
            min_level = int(form_data["min_level"])
            max_level = int(form_data["max_level"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("min_level and max_level must be integers") from exc

        if min_level < 0 or min_level > 100:
            raise ValueError("min_level must be between 0 and 100")
        if max_level < 0 or max_level > 100:
            raise ValueError("max_level must be between 0 and 100")
        if min_level >= max_level:
            raise ValueError("min_level must be less than max_level")

        return {
            "min_level": min_level,
            "max_level": max_level,
        }

    def write_controls(self, process_cfg: dict[str, Any], controls: dict[str, Any]) -> None:
        client = ModbusTcpClient(
            process_cfg["plc_ip"],
            port=process_cfg["plc_modbus_port"],
            timeout=2,
        )

        try:
            client.connect()
            result = client.write_registers(
                address=MIN_LEVEL_ADDR,
                values=[controls["min_level"], controls["max_level"]],
                device_id=DEVICE_ID,
            )
            if result.isError():
                raise RuntimeError("Modbus write failed")
        finally:
            client.close()
