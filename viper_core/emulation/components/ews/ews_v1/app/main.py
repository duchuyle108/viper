from __future__ import annotations

import os
import subprocess
import threading
from pathlib import Path
from typing import Any

import uvicorn

from app.background_activities.background_activity import run_background_activity_loop
from app.background_activities.sambacry_watch import run_sambacry_watch_loop
from app.core.config import get_component_name, get_log_level
from app.core.inventory import build_plc_inventory
from app.mgmt_api import EwSMgmtProvider
from app.plcctl.modbus_client import check_modbus
from common.logging import configure_component_logging, get_default_log_file_path
from common.mgmt_api import MgmtApiConfig, create_mgmt_api


component_name = get_component_name()
os.environ.setdefault("MGMT_API_LOG_FILE_PATH", get_default_log_file_path(component_name))
mgmt_config = MgmtApiConfig.from_env()
logger = configure_component_logging(
    component_name=component_name,
    log_file_path=mgmt_config.log_file_path,
    log_level=get_log_level(),
)

APP_ROOT = Path("/opt/ews")
INSTALL_ARTEFACTS_SCRIPT = APP_ROOT / "scripts" / "install-artefacts.sh"


def _run_script(path: Path) -> None:
    logger.info("running_script path=%s", path)
    subprocess.run([str(path)], check=True)


def _start_service(name: str) -> None:
    logger.info("starting_service service=%s", name)
    subprocess.run(["service", name, "start"], check=True)


def _start_background_thread(target, name: str) -> threading.Thread:
    thread = threading.Thread(target=target, daemon=True, name=name)
    thread.start()
    return thread


def get_status_snapshot() -> dict[str, Any]:
    processes: list[dict[str, Any]] = []
    online_count = 0

    for plc in build_plc_inventory():
        online = check_modbus(plc)
        if online:
            online_count += 1
        processes.append(
            {
                "name": plc["name"],
                "type": plc["process_type"],
                "plc_ip": plc["ip"],
                "plc_web_port": plc["web_port"],
                "plc_modbus_port": plc["modbus_port"],
                "plc_device_id": plc["device_id"],
                "online": online,
            }
        )

    return {
        "process_count": len(processes),
        "online_process_count": online_count,
        "offline_process_count": len(processes) - online_count,
        "processes": processes,
    }


def run_mgmt_api() -> None:
    app = create_mgmt_api(
        provider=EwSMgmtProvider(status_snapshot_fn=get_status_snapshot),
        config=mgmt_config,
    )
    logger.info(
        "starting_ews_mgmt_api component=%s host=%s port=%s",
        component_name,
        mgmt_config.host,
        mgmt_config.port,
    )
    uvicorn.run(app, host=mgmt_config.host, port=mgmt_config.port, log_level="info")


def bootstrap() -> None:
    _run_script(INSTALL_ARTEFACTS_SCRIPT)
    Path("/var/run/sshd").mkdir(parents=True, exist_ok=True)
    _start_service("openbsd-inetd")
    _start_service("smbd")
    _start_service("nmbd")


def main() -> None:
    bootstrap()

    _start_background_thread(run_mgmt_api, "ews-mgmt-api")
    _start_background_thread(run_sambacry_watch_loop, "ews-sambacry-watch")
    _start_background_thread(run_background_activity_loop, "ews-background-activity")

    logger.info("starting_service service=sshd")
    subprocess.run(["/usr/sbin/sshd", "-D"], check=True)


if __name__ == "__main__":
    main()
