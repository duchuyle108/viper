import json
import logging
import os
import threading
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

from pymodbus.datastore import ModbusSequentialDataBlock, ModbusServerContext, ModbusDeviceContext
from pymodbus.server import StartTcpServer

from src.common.helpers import as_bool, as_int, as_str, float_to_modbus_registers, modbus_registers_to_float

log = logging.getLogger(__name__)


# ----------------------------
# Modbus config (env -> dataclass)
# ----------------------------

@dataclass(frozen=True)
class ModbusConfig:
    """
    All runtime config comes from MODBUS_CONFIG_JSON.

    Example:
      MODBUS_CONFIG_JSON='{"active":1,"host":"0.0.0.0","port":5020,"unit_id":1}'
    """
    active: bool = False
    host: str = "0.0.0.0"
    port: int = 5020
    unit_id: int = 1

    @staticmethod
    def from_env(env: Optional[Mapping[str, str]] = None) -> "ModbusConfig":
        env = env or os.environ
        raw = (env.get("MODBUS_CONFIG_JSON") or "").strip()
        if not raw:
            return ModbusConfig()

        try:
            cfg = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"MODBUS_CONFIG_JSON is not valid JSON: {e}") from e

        if not isinstance(cfg, dict):
            raise ValueError("MODBUS_CONFIG_JSON must decode to a JSON object/dict")

        return ModbusConfig(
            active=as_bool(cfg.get("active"), name="modbus-active", default=ModbusConfig.active),
            host=as_str(cfg.get("host"), name="modbus-host", default=ModbusConfig.host),
            port=as_int(cfg.get("port"), name="modbus-port", default=ModbusConfig.port),
            unit_id=as_int(cfg.get("unit_id"), name="modbus-unit-id", default=ModbusConfig.unit_id),
        )


# ----------------------------
# Datablock with write hook (event-triggered)
# ----------------------------

class _HookedBlock(ModbusSequentialDataBlock):
    """Intercepts Modbus writes and forwards them to an on_write callback."""

    def __init__(self, address: int, values: list[int], kind: str, on_write):
        super().__init__(address, values)
        self._kind = kind  # "co" or "hr"
        self._on_write = on_write

    def setValues(self, address, values):  # noqa: N802 (pymodbus naming)
        super().setValues(address, values)
        try:
            self._on_write(self._kind, int(address), list(values))
        except Exception:
            log.exception("Modbus write hook failed (kind=%s address=%s values=%s)", self._kind, address, values)

    def setValuesWithoutCallback(self, address, values):  # noqa: N802 (pymodbus naming)
        super().setValues(address, values)


# ----------------------------
# Modbus server
# ----------------------------

class ModbusServer:
    """
    Tick-aligned sensor publishing + event-triggered actuator writes.

    - Schema: ONLY from process.MODBUS_SCHEMA
    - Sensors: updated ONLY when update_sensors() is called (e.g., once per simulation tick)
    - Actuators: updated event-driven when PLC writes coils/holding registers

    Usage:
      cfg = ModbusConfig.from_env(os.environ)
      srv = ModbusServer(process, cfg, lock=lock)
      srv.start()
      # in simulation loop:
      process.step(dt)
      srv.update_sensors()
    """

    def __init__(
        self,
        process: Any,
        config: Optional[ModbusConfig] = None,
        *,
        lock: Optional[threading.RLock] = None,
    ):
        self._process = process
        self._config = config or ModbusConfig()
        self._lock = lock  # optional shared lock (recommended)

        schema = getattr(process, "MODBUS_SCHEMA", None)
        if not isinstance(schema, Mapping):
            raise ValueError("Process must define MODBUS_SCHEMA as a mapping (dict-like)")

        self._inputs = dict(schema.get("input", {}) or {})
        self._coils = dict(schema.get("coils", {}) or {})
        self._holding = dict(schema.get("holding_registers", {}) or {})

        self._co_block, self._hr_block, self._ir_block, self._context = self._build_context()
        self.sync_actuators()
        self.update_sensors()

        self._thread: Optional[threading.Thread] = None

    @property
    def config(self) -> ModbusConfig:
        return self._config

    def start(self) -> Optional[threading.Thread]:
        """Starts ModbusTCP server thread if active; returns thread or None."""
        if not self._config.active:
            return None

        if self._thread and self._thread.is_alive():
            return self._thread

        def server_loop() -> None:
            log.info(
                "ModbusTCP listening on %s:%d (unit_id=%d)",
                self._config.host,
                self._config.port,
                self._config.unit_id,
            )
            StartTcpServer(self._context, address=(self._config.host, self._config.port))

        self._thread = threading.Thread(target=server_loop, name="modbus-server", daemon=True)
        self._thread.start()
        return self._thread

    def update_sensors(self) -> None:
        """
        Call once per simulation tick to refresh input registers from process.get_sensors().

        This makes input registers reflect the tick boundary (not a separate polling period).
        """
        def _exec() -> None:
            sensors = self._process.get_sensors()
            for name, e in self._inputs.items():
                addr = int(e["address"])
                typ = str(e.get("type", "int")).lower().strip()
                val = sensors.get(name, 0)

                if typ == "float":
                    hi, lo = float_to_modbus_registers(float(val))
                    self._ir_block.setValues(addr, [hi, lo])
                elif typ == "bool":
                    self._ir_block.setValues(addr, [1 if bool(val) else 0])
                else:
                    self._ir_block.setValues(addr, [int(val) & 0xFFFF])


        if self._lock is None:
            _exec()
        else:
            with self._lock:
                _exec()

    def sync_actuators(self) -> None:
        """
        Used to set the current actuator of the process onto the Modbus coils/holding registers,
        e.g., after a reset or when the process state is externally modified.
        :return:
        """

        def _exec() -> None:
            actuators = self._process.get_actuators()
            for name, e in self._coils.items():
                addr = int(e["address"])
                typ = str(e.get("type", "int")).lower().strip()
                val = actuators.get(name, 0)

                if typ == "bool":
                    self._co_block.setValuesWithoutCallback(addr, [val])
                else:
                    log.warning("Unsupported coil type '%s' for actuator '%s'; skipping sync", typ, name)

            for name, e in self._holding.items():
                addr = int(e["address"])
                typ = str(e.get("type", "int")).lower().strip()
                val = actuators.get(name, 0)

                if typ == "float":
                    hi, lo = float_to_modbus_registers(float(val))
                    self._hr_block.setValuesWithoutCallback(addr, [hi, lo])
                elif typ == "bool":
                    self._hr_block.setValuesWithoutCallback(addr, [1 if bool(val) else 0])
                else:
                    self._hr_block.setValuesWithoutCallback(addr, [int(val) & 0xFFFF])

        if self._lock is None:
            _exec()
        else:
            with self._lock:
                _exec()

    # ----------------------------
    # Internal helpers
    # ----------------------------

    def _span(self, t: str) -> int:
        return 2 if str(t).lower().strip() == "float" else 1

    def _max_reg_size(self, section: Dict[str, Dict[str, Any]]) -> int:
        m = 0
        for entry in section.values():
            addr = int(entry["address"])
            m = max(m, addr + self._span(entry.get("type", "int")))
        return max(1, m)

    def _build_context(self) -> Tuple[_HookedBlock,_HookedBlock,ModbusSequentialDataBlock, ModbusServerContext]:
        co_size = max(1, (max(int(e["address"]) for e in self._coils.values()) + 1) if self._coils else 1)
        hr_size = self._max_reg_size(self._holding)
        ir_size = self._max_reg_size(self._inputs)

        print(f"Computed sizes: IR={ir_size} CO={co_size} HR={hr_size}")

        ir_block = ModbusSequentialDataBlock(0, [0] * ir_size)
        print("IR block start:", ir_block.address)
        print("Evaluation:" ,ir_block.getValues(0, 4))

        di_block = ModbusSequentialDataBlock(0, [0])  # unused placeholder

        def on_write(kind: str, address: int, values: list[int]) -> None:
            """
            Event-triggered reaction to PLC writes.

            Simple-first behavior:
              - Only reacts when write starting address matches a schema entry.
              - For floats in holding registers: expects 2 registers starting at address.
            """
            def _apply() -> None:
                actuators: Dict[str, Any] = {}

                if kind == "co":
                    written = {address + i: bool(int(v) & 1) for i, v in enumerate(values)}
                    for name, e in self._coils.items():
                        a = int(e["address"])
                        if a in written:
                            actuators[name] = written[a]

                elif kind == "hr":
                    for name, e in self._holding.items():
                        addr = int(e["address"])
                        typ = str(e.get("type", "int")).lower().strip()

                        if typ == "float":
                            if addr == address and len(values) >= 2:
                                actuators[name] = modbus_registers_to_float(values[0], values[1])
                        else:
                            if addr == address and values:
                                actuators[name] = int(values[0])

                if actuators:
                    setter = getattr(self._process, "set_actuators", None)
                    if callable(setter):
                        setter(actuators)
                    else:
                        log.warning("Process has no set_actuators(dict); ignoring Modbus writes: %s", actuators)

            if self._lock is None:
                _apply()
            else:
                with self._lock:
                    _apply()

        co_block = _HookedBlock(0, [0] * co_size, "co", on_write)
        hr_block = _HookedBlock(0, [0] * hr_size, "hr", on_write)

        device = ModbusDeviceContext(di=di_block, co=co_block, hr=hr_block, ir=ir_block)
        context = ModbusServerContext(devices={self._config.unit_id: device}, single=False)

        return co_block, hr_block, ir_block, context
