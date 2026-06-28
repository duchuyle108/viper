from __future__ import annotations

from collections.abc import Mapping
import threading
from typing import Any

from app.core.config import get_process_configs
from app.core.process_registry import get_process_handler

PLC_CACHE: dict[str, dict[str, Any]] = {}
PLC_CACHE_LOCK = threading.Lock()


def load_processes() -> list[dict[str, Any]]:
    return get_process_configs()


def get_process_assets(processes: list[dict[str, Any]]) -> dict[str, list[str]]:
    css_files: list[str] = []
    js_files: list[str] = []
    seen_css: set[str] = set()
    seen_js: set[str] = set()

    for process_cfg in processes:
        handler = get_process_handler(process_cfg["type"])
        for css_file in getattr(handler, "css_files", []):
            if css_file not in seen_css:
                seen_css.add(css_file)
                css_files.append(css_file)
        for js_file in getattr(handler, "js_files", []):
            if js_file not in seen_js:
                seen_js.add(js_file)
                js_files.append(js_file)

    return {
        "css_files": css_files,
        "js_files": js_files,
    }


def read_process_state(process_cfg: dict[str, Any]) -> dict[str, Any]:
    handler = get_process_handler(process_cfg["type"])
    return handler.read_state(process_cfg)


def refresh_process_cache() -> None:
    updated_cache: dict[str, dict[str, Any]] = {}

    for process_cfg in load_processes():
        process_state = read_process_state(process_cfg)
        updated_cache[process_cfg["name"]] = process_state

    with PLC_CACHE_LOCK:
        PLC_CACHE.clear()
        PLC_CACHE.update(updated_cache)


def build_process_placeholder(process_cfg: dict[str, Any]) -> dict[str, Any]:
    handler = get_process_handler(process_cfg["type"])
    return {
        "id": process_cfg["name"],
        "name": process_cfg["name"],
        "type": process_cfg["type"],
        "template_name": handler.template_name,
        "static_asset_prefix": getattr(handler, "static_asset_prefix", "/static"),
        "online": False,
        "error": "Waiting for initial poll",
        "plc_ip": process_cfg["plc_ip"],
        "plc_modbus_port": process_cfg["plc_modbus_port"],
    }


def parse_process_controls(process_cfg: dict[str, Any], form_data: Mapping[str, Any]) -> dict[str, Any]:
    handler = get_process_handler(process_cfg["type"])
    return handler.parse_control_form(form_data)


def write_process_controls(process_cfg: dict[str, Any], controls: dict[str, Any]) -> None:
    handler = get_process_handler(process_cfg["type"])
    handler.write_controls(process_cfg, controls)


def get_cached_processes() -> list[dict[str, Any]]:
    with PLC_CACHE_LOCK:
        return list(PLC_CACHE.values())


def get_current_processes() -> list[dict[str, Any]]:
    cached_by_name = {process["name"]: process for process in get_cached_processes()}
    return [cached_by_name.get(process_cfg["name"], build_process_placeholder(process_cfg)) for process_cfg in load_processes()]


def get_process_by_name(process_name: str) -> dict[str, Any] | None:
    return next((process for process in load_processes() if process["name"] == process_name), None)
