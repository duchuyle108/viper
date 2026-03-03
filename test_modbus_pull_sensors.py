# scripts/test_modbus_pull_sensors_basic_water_tank.py
from __future__ import annotations

import argparse
import struct
import time
from typing import List

from pymodbus.client import ModbusTcpClient

from viper_core.emulation.components.physical_process.src.common.helpers import modbus_registers_to_float


def read_sensors(client: ModbusTcpClient) -> dict:
    m = client.read_input_registers(address=0, count=4, device_id=1)
    if m.isError():
        raise RuntimeError(f"read_input_registers failed (addr=0,count=4): {m}")
    level  = modbus_registers_to_float(m.registers[0], m.registers[1])
    level_pct = modbus_registers_to_float(m.registers[2], m.registers[3])

    return {"level": level, "level_pct": level_pct}

def read_actuators(client: ModbusTcpClient) -> dict:
    m = client.read_coils(address=0, count=2, device_id=1)
    if m.isError():
        raise RuntimeError(f"read_coils failed (addr=0,count=2): {m}")
    pump = m.bits[0]
    valve = m.bits[1]

    return {"pump": pump, "valve": valve}

def change_actuators(client: ModbusTcpClient, pump: bool, valve: bool) -> None:
    m = client.write_coils(address=0, values=[pump, valve], device_id=1)
    if m.isError():
        raise RuntimeError(f"write_coils failed (addr=0,values=[{pump},{valve}]): {m}")


def main() -> None:
    p = argparse.ArgumentParser(description="Poll IR sensors (0-based server).")
    p.add_argument("--host", default="192.168.193.133")
    p.add_argument("--port", type=int, default=5020)
    p.add_argument("--unit", type=int, default=1)
    p.add_argument("--period", type=float, default=1.0)
    p.add_argument("--samples", type=int, default=0, help="0=infinite")
    args = p.parse_args()

    client = ModbusTcpClient(args.host, port=args.port)
    client.connect()

    if not client.connect():
        raise RuntimeError(f"Could not connect to Modbus server at {args.host}:{args.port}")

    change_actuators(client, pump=True, valve=True)

    try:
        i = 0
        while args.samples == 0 or i < args.samples:
            print(read_sensors(client), read_actuators(client))

            i += 1
            time.sleep(args.period)
    finally:
        client.close()


if __name__ == "__main__":
    main()
