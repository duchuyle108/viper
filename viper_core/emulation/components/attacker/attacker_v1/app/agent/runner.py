import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from app.agent.strategy import get_mode

CURRENT_ACTION = {
    "status": "idle",
    "action": None,
    "started_at": None,
    "finished_at": None,
    "detail": "",
    "steps": [],
    "pid": None,
    "returncode": None,
    "latest_action": None,
}

CURRENT_PROCESS: subprocess.Popen | None = None

RESULT_PATH = Path("/tmp/viper_attacker_result.json")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_time(value: str | None) -> datetime | None:
    if value is None:
        return None

    return datetime.fromisoformat(value)


def calculate_duration() -> float | None:
    started_at = parse_time(CURRENT_ACTION["started_at"])

    if started_at is None:
        return None

    if CURRENT_ACTION["finished_at"] is not None:
        finished_at = parse_time(CURRENT_ACTION["finished_at"])
    else:
        finished_at = datetime.now(timezone.utc)

    if finished_at is None:
        return None

    return round((finished_at - started_at).total_seconds(), 6)


def enrich_status() -> dict:
    mode = get_mode()

    status = dict(CURRENT_ACTION)
    status["duration_seconds"] = calculate_duration()
    status["strategy"] = mode["strategy"]
    status["stealth_level"] = mode["stealth_level"]

    return status


def start_action(action_name: str, payload: dict) -> dict:
    global CURRENT_PROCESS

    refresh_status()

    if CURRENT_ACTION["status"] == "running":
        raise RuntimeError("An action is already running")

    if RESULT_PATH.exists():
        RESULT_PATH.unlink()

    command = [
        sys.executable,
        "-m",
        "app.agent.worker",
        action_name,
        json.dumps(payload),
        str(RESULT_PATH),
    ]

    CURRENT_PROCESS = subprocess.Popen(
        command,
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=os.environ.copy(),
    )

    latest_payload = dict(payload)

    if action_name == "scan_network":
        latest_payload["host_id"] = "all"
        latest_payload.pop("process_id", None)
    elif action_name == "tamper_process":
        process_id = latest_payload.get("process_id")

        if isinstance(process_id, str):
            if process_id.startswith("process-"):
                latest_payload["process_id"] = process_id
            elif process_id.isdigit():
                latest_payload["process_id"] = f"process-{process_id}"

    latest_action = {
        "action": action_name,
        "payload": latest_payload,
    }

    CURRENT_ACTION.update({
        "status": "running",
        "action": action_name,
        "started_at": utc_now(),
        "finished_at": None,
        "detail": "",
        "steps": [],
        "pid": CURRENT_PROCESS.pid,
        "returncode": None,
        "latest_action": latest_action,
    })

    return enrich_status()


def refresh_status() -> dict:
    global CURRENT_PROCESS

    if CURRENT_PROCESS is None:
        return enrich_status()

    returncode = CURRENT_PROCESS.poll()

    if returncode is None:
        return enrich_status()

    CURRENT_ACTION["returncode"] = returncode
    CURRENT_ACTION["finished_at"] = utc_now()

    if RESULT_PATH.exists():
        try:
            result = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
            CURRENT_ACTION["status"] = result.get("status", "completed")
            CURRENT_ACTION["detail"] = result.get("detail", "")
            CURRENT_ACTION["steps"] = result.get("steps", [])
        except json.JSONDecodeError:
            CURRENT_ACTION["status"] = "failed"
            CURRENT_ACTION["detail"] = "Invalid action result file"
    elif returncode == 0:
        CURRENT_ACTION["status"] = "completed"
        CURRENT_ACTION["detail"] = "Action completed without result file"
    else:
        CURRENT_ACTION["status"] = "failed"
        CURRENT_ACTION["detail"] = f"Action failed with return code {returncode}"

    CURRENT_PROCESS = None

    return enrich_status()


def get_status() -> dict:
    return refresh_status()


def abort_current_action() -> dict:
    global CURRENT_PROCESS

    refresh_status()

    if CURRENT_PROCESS is None:
        return enrich_status()

    CURRENT_ACTION["status"] = "aborting"
    CURRENT_ACTION["detail"] = "Abort requested"

    try:
        os.killpg(CURRENT_PROCESS.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass

    deadline = time.time() + 2.0

    while time.time() < deadline:
        if CURRENT_PROCESS.poll() is not None:
            break

        time.sleep(0.1)

    if CURRENT_PROCESS.poll() is None:
        try:
            os.killpg(CURRENT_PROCESS.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    CURRENT_PROCESS.wait(timeout=2)

    CURRENT_ACTION["status"] = "aborted"
    CURRENT_ACTION["finished_at"] = utc_now()
    CURRENT_ACTION["returncode"] = CURRENT_PROCESS.returncode
    CURRENT_ACTION["detail"] = "Action process killed"

    CURRENT_PROCESS = None

    return enrich_status()
