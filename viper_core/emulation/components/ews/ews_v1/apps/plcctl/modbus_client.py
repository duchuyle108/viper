from typing import Any

from pymodbus.client import ModbusTcpClient


KIND_ALIASES = {
    "all": None,
    "hr": "holding_register",
    "holding": "holding_register",
    "holding_register": "holding_register",
    "ir": "input_register",
    "input": "input_register",
    "input_register": "input_register",
    "coil": "coil",
    "coils": "coil",
    "discrete": "discrete_input",
    "di": "discrete_input",
    "discrete_input": "discrete_input",
}


def modbus_client(plc: dict[str, Any]) -> ModbusTcpClient:
    return ModbusTcpClient(
        host=plc["ip"],
        port=int(plc.get("modbus_port", 502)),
        timeout=3.0,
    )


def check_modbus(plc: dict[str, Any]) -> bool:
    client = modbus_client(plc)

    try:
        if not client.connect():
            return False

        result = client.read_holding_registers(
            address=0,
            count=1,
            device_id=int(plc.get("device_id", 1)),
        )

        return not result.isError()

    except Exception:
        return False

    finally:
        client.close()


def read_tag(client: ModbusTcpClient, plc: dict[str, Any], tag: dict[str, Any]):
    address = int(tag["address"])
    count = int(tag.get("count", 1))
    device_id = int(plc.get("device_id", 1))

    kind = tag["kind"]

    if kind == "holding_register":
        return client.read_holding_registers(
            address=address,
            count=count,
            device_id=device_id,
        )

    if kind == "input_register":
        return client.read_input_registers(
            address=address,
            count=count,
            device_id=device_id,
        )

    if kind == "coil":
        return client.read_coils(
            address=address,
            count=count,
            device_id=device_id,
        )

    if kind == "discrete_input":
        return client.read_discrete_inputs(
            address=address,
            count=count,
            device_id=device_id,
        )

    raise ValueError(f"Unsupported tag kind: {kind}")


def print_result(name: str, tag: dict[str, Any], result) -> None:
    kind = tag["kind"]

    if result.isError():
        print(f"{name:<15} {kind:<18} ERROR: {result}")
        return

    if kind in {"coil", "discrete_input"}:
        count = int(tag.get("count", 1))
        print(f"{name:<15} {kind:<18} {result.bits[:count]}")
        return

    if kind in {"holding_register", "input_register"}:
        print(f"{name:<15} {kind:<18} {result.registers}")
        return

    print(f"{name:<15} {kind:<18} UNKNOWN_KIND")