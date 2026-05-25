from pymodbus.client import ModbusTcpClient

from app.config import load_plc_config


def load_plcs() -> list[dict]:
    return load_plc_config()


def read_tank(plc: dict) -> dict:
    client = ModbusTcpClient(
        plc["ip"],
        port=plc["port"],
        timeout=2,
    )

    try:
        client.connect()

        level = client.read_input_registers(
            address=plc["level_addr"],
            count=2,
            device_id=plc["unit_id"],
        )

        parameters = client.read_holding_registers(
            address=plc["min_level_addr"],
            count=2,
            device_id=plc["unit_id"],
        )

        outputs = client.read_coils(
            address=800,
            count=2,
            device_id=plc["unit_id"],
        )

        if level.isError() or parameters.isError() or outputs.isError():
            raise RuntimeError("Modbus read failed")

        return {
            "id": plc["id"],
            "name": plc["name"],
            "online": True,
            "level": level.registers[0],
            "level_pct": level.registers[1],
            "min_level": parameters.registers[0],
            "max_level": parameters.registers[1],
            "pump": bool(outputs.bits[0]),
            "valve": bool(outputs.bits[1]),
        }

    except Exception as exc:
        return {
            "id": plc["id"],
            "name": plc["name"],
            "online": False,
            "error": str(exc),
        }

    finally:
        client.close()


def write_parameters(
    plc: dict,
    min_level: int,
    max_level: int,
) -> None:
    client = ModbusTcpClient(
        plc["ip"],
        port=plc["port"],
        timeout=2,
    )

    try:
        client.connect()

        result = client.write_registers(
            address=plc["min_level_addr"],
            values=[
                min_level,
                max_level,
            ],
            device_id=plc["unit_id"],
        )

        if result.isError():
            raise RuntimeError("Modbus write failed")

    finally:
        client.close()