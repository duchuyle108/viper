# runtime.py
from __future__ import annotations

import importlib
import json
import logging
import os
import signal
import threading
from typing import Any, Dict, Type

from src.base_process.base_process import BaseProcess
from src.common.modbus_server import ModbusConfig, ModbusServer
from src.common.rest_api import RestApiConfig, RestApiServer
from src.common.simulation_loop import start_simulation_loop

ENV_PROCESS_CLASS = "PROCESS_CLASS"          # "module:ClassName"
ENV_CONFIG_JSON = "PROCESS_CONFIG_JSON"      # JSON object string


def _import_class(spec: str) -> Type[Any]:
    if ":" not in spec:
        raise ValueError(f"{ENV_PROCESS_CLASS} must be 'module:ClassName', got: {spec!r}")
    mod_name, cls_name = spec.split(":", 1)
    mod = importlib.import_module(mod_name)
    try:
        return getattr(mod, cls_name)
    except AttributeError as e:
        raise ImportError(f"Class {cls_name!r} not found in module {mod_name!r}") from e


def _load_cfg_from_env() -> Dict[str, Any]:
    """
    Loads config from PROCESS_CONFIG_JSON.
    Returns {} if not provided.
    """
    raw = os.getenv(ENV_CONFIG_JSON, "").strip()
    if not raw:
        return {}
    try:
        cfg = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid {ENV_CONFIG_JSON}: {e}") from e
    if not isinstance(cfg, dict):
        raise ValueError(f"{ENV_CONFIG_JSON} must decode to a JSON object (dict).")
    return cfg


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    log = logging.getLogger("runtime")

    proc_spec = os.getenv(ENV_PROCESS_CLASS, "").strip()
    if not proc_spec:
        raise RuntimeError(
            f"{ENV_PROCESS_CLASS} is not set. Example: "
            f"'src.basic_water_tank.basic_water_tank:BasicWaterTank'."
        )

    ProcessCls = _import_class(proc_spec)
    cfg = _load_cfg_from_env()

    process = ProcessCls(cfg)
    if not isinstance(process, BaseProcess):
        raise TypeError(f"{proc_spec} did not instantiate a BaseProcess (got {type(process).__name__}).")

    lock = threading.RLock()
    stop_event = threading.Event()

    def _handle_signal(signum, frame) -> None:  # noqa: ARG001
        log.info("Signal received, stopping...")
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    # Start Modbus server first so we can pass publish_sensors into the simulation loop.
    modbus_cfg = ModbusConfig.from_env()
    modbus_server = ModbusServer(process=process, config=modbus_cfg, lock=lock)
    modbus_thread = modbus_server.start()
    if modbus_thread is not None:
        log.info("Modbus server started on %s:%s (unit_id=%s)", modbus_cfg.host, modbus_cfg.port, modbus_cfg.unit_id)
    else:
        log.info("Modbus server inactive (set MODBUS_CONFIG_JSON active=1 to enable).")

    # Start simulation loop:
    # - process.tick() every dt
    # - then publish sensors to Modbus IR once per tick (Option A)
    start_simulation_loop(
        process=process,
        lock=lock,
        stop_event=stop_event,
        on_tick=(modbus_server.update_sensors if modbus_thread is not None else None),
    )
    log.info("Simulation loop started (dt=%ss).", float(process.meta.time_interval))

    # Start REST API server
    rest_cfg = RestApiConfig.from_env()
    rest_server = RestApiServer(process=process, config=rest_cfg, lock=lock)
    rest_thread = rest_server.start()
    if rest_thread is not None:
        log.info("REST API started on %s:%s", rest_cfg.host, rest_cfg.port)
    else:
        log.info("REST API inactive (set REST_API_CONFIG_JSON active=1 to enable).")

    # Block until shutdown signal
    stop_event.wait()

    # Best-effort cleanup
    try:
        with lock:
            process.reset()
    except Exception:
        log.exception("Failed to reset process during shutdown.")

    log.info("Stopped.")


if __name__ == "__main__":
    main()
