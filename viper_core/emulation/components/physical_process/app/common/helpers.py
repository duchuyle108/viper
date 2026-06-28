from typing import Any, Tuple
import struct

def as_int(x: Any, *, name: str, default: int) -> int:
    if x is None:
        return default
    try:
        return int(x)
    except Exception as e:
        raise ValueError(f"Invalid int for '{name}': {x!r}") from e

def as_float(x: Any, *, name: str, default: float) -> float:
    if x is None:
        return default
    try:
        return float(x)
    except Exception as e:
        raise ValueError(f"Invalid float for '{name}': {x!r}") from e

def as_bool(x: Any, *, name: str, default: bool) -> bool:
    if x is None:
        return default
    if isinstance(x, bool):
        return x
    if isinstance(x, (int, float)):
        return bool(x)
    if isinstance(x, str):
        if x.lower() in ("1", "true", "yes", "on"):
            return True
        if x.lower() in ("0", "false", "no", "off"):
            return False
    raise ValueError(f"Invalid bool for '{name}': {x!r}")

def as_str(x: Any,*, name: str, default: str) -> str:
    if x is None:
        return default
    try:
        return str(x)
    except Exception as e:
        raise ValueError(f"Invalid float for '{name}': {x!r}") from e

def clamp(v: float, lo: float, hi: float) -> float:
    if lo > hi:
        raise ValueError(f"Invalid clamp bounds: lo({lo}) > hi({hi}).")
    return max(lo, min(hi, v))

# ----------------------------
# Encoding: float32 <-> 2x u16 registers (little-endian)
# ----------------------------

def float_to_modbus_registers(x: float) -> Tuple[int, int]:
    b = struct.pack("<f", float(x))
    return struct.unpack("<HH", b)


def modbus_registers_to_float(lo: int, hi: int) -> float:
    b = struct.pack("<HH", int(lo) & 0xFFFF, int(hi) & 0xFFFF)
    return struct.unpack("<f", b)[0]


def modbus_address_offset(address: int, base_address: int) -> int:
    if address < base_address:
        raise ValueError(f"Address {address} is below base address {base_address}.")
    return address - base_address