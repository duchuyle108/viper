import importlib
import json
import os
import signal
import threading
from typing import Any, Type

import uvicorn

from app.base_process.base_process import BaseProcess
from app.basic_water_tank.basic_water_tank import BasicWaterTank
from app.common.config import get_component_name, get_log_level, get_modbus_config, get_process_class_spec, get_process_init_config
from app.common.modbus_server import ModbusConfig, ModbusServer
from app.common.simulation_loop import start_simulation_loop
from app.mgmt_api import PhysicalProcessMgmtProvider
from common.logging import configure_component_logging, get_default_log_file_path
from common.mgmt_api import MgmtApiConfig, create_mgmt_api

PROCESS_CLASS_REGISTRY: dict[str, type[BaseProcess]] = {
    "BasicWaterTank": BasicWaterTank,
    "basic_water_tank": BasicWaterTank,
}


def _import_class(spec: str) -> Type[Any]:
    registry_match = PROCESS_CLASS_REGISTRY.get(spec)
    if registry_match is not None:
        return registry_match

    if ":" not in spec:
        known = ", ".join(sorted(PROCESS_CLASS_REGISTRY))
        raise ValueError(f"Unknown process_class {spec!r}. Known aliases: {known}")
    mod_name, cls_name = spec.split(":", 1)
    mod = importlib.import_module(mod_name)
    try:
        return getattr(mod, cls_name)
    except AttributeError as exc:
        raise ImportError(f"Class {cls_name!r} not found in module {mod_name!r}") from exc


def _start_mgmt_api_thread(provider: PhysicalProcessMgmtProvider, config: MgmtApiConfig) -> threading.Thread:
    app = create_mgmt_api(provider=provider, config=config)

    def _serve() -> None:
        uvicorn.run(
            app,
            host=config.host,
            port=config.port,
            log_level="info",
        )

    thread = threading.Thread(target=_serve, daemon=True, name="mgmt-api")
    thread.start()
    return thread


def main() -> None:
    component_name = get_component_name()
    os.environ.setdefault("MGMT_API_LOG_FILE_PATH", get_default_log_file_path(component_name))
    mgmt_cfg = MgmtApiConfig.from_env()
    log = configure_component_logging(
        component_name=component_name,
        log_file_path=mgmt_cfg.log_file_path,
        log_level=get_log_level(),
    )

    proc_spec = get_process_class_spec().strip()
    process_class = _import_class(proc_spec)
    process_config = get_process_init_config()

    process = process_class(process_config)
    if not isinstance(process, BaseProcess):
        raise TypeError(f"{proc_spec} did not instantiate a BaseProcess (got {type(process).__name__}).")

    lock = threading.RLock()
    stop_event = threading.Event()

    def _handle_signal(signum, frame) -> None:  # noqa: ARG001
        log.info("Signal received, stopping...")
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    os.environ["MODBUS_CONFIG_JSON"] = json.dumps(get_modbus_config())
    modbus_cfg = ModbusConfig.from_env()
    modbus_server = ModbusServer(process=process, config=modbus_cfg, lock=lock)
    modbus_thread = modbus_server.start()
    if modbus_thread is not None:
        log.info("Modbus server started on %s:%s (unit_id=%s)", modbus_cfg.host, modbus_cfg.port, modbus_cfg.unit_id)
    else:
        log.info("Modbus server inactive in runtime config.")

    start_simulation_loop(
        process=process,
        lock=lock,
        stop_event=stop_event,
        on_tick=(modbus_server.update_sensors if modbus_thread is not None else None),
    )
    log.info("Simulation loop started (dt=%ss).", float(process.meta.time_interval))

    mgmt_provider = PhysicalProcessMgmtProvider(
        process=process,
        lock=lock,
        modbus_server=modbus_server,
    )
    _start_mgmt_api_thread(provider=mgmt_provider, config=mgmt_cfg)
    log.info("Management API started on %s:%s", mgmt_cfg.host, mgmt_cfg.port)

    stop_event.wait()

    try:
        with lock:
            process.reset()
    except Exception:
        log.exception("Failed to reset process during shutdown.")

    log.info("Stopped.")


if __name__ == "__main__":
    main()
