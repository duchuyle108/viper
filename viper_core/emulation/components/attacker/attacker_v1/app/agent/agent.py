import json
import os
import random
import signal
import subprocess
import sys
import time
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.actions import exploit_host, idle, inspect_host, scan_host, scan_network, tamper_process
from app.agent.action_space import build_action_space as build_action_space_from_hosts
from app.core.config import ATTACKER_STEALTH_LEVEL, ATTACKER_STRATEGY
from app.core.registry import get_hosts
from app.agent.strategy.base import AttackerStrategy


@dataclass(frozen=True)
class AttackerAction:
    action_type: str
    target_host: str | None = None
    target_process: str | None = None

    def normalised(self) -> "AttackerAction":
        return AttackerAction(
            action_type=self.action_type,
            target_host=self.target_host,
            target_process=self.target_process,
        )

    def validate(self) -> "AttackerAction":
        action = self.normalised()
        action_type = action.action_type

        valid_actions = {
            "idle",
            "scan_network",
            "scan_host",
            "exploit_host",
            "inspect_host",
            "tamper_process",
        }
        if action_type not in valid_actions:
            raise ValueError(f"Unsupported action: {action_type}")

        if action_type in {"scan_host", "exploit_host", "inspect_host"} and not action.target_host:
            raise ValueError("target_host is required")

        if action_type in {"idle", "scan_network", "scan_host", "exploit_host", "inspect_host"} and action.target_process:
            raise ValueError(f"target_process is not allowed for action: {action_type}")

        if action_type == "tamper_process":
            if not action.target_host:
                raise ValueError("target_host is required")
            if not action.target_process:
                raise ValueError("target_process is required")
            if action.target_process.isdigit():
                raise ValueError("target_process must be a process name string, not a numeric index")

        return action

    def to_dict(self) -> dict[str, Any]:
        return asdict(self.validate())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AttackerAction":
        return cls(
            action_type=str(data.get("action_type", "")),
            target_host=_as_optional_string(data.get("target_host")),
            target_process=_as_optional_string(data.get("target_process")),
        ).validate()


class AttackerAgent:
    def __init__(self) -> None:
        self.strategy = ATTACKER_STRATEGY
        self.stealth_level = ATTACKER_STEALTH_LEVEL
        self.latest_action: AttackerAction | None = None
        self._current_process: subprocess.Popen | None = None
        self._result_path = Path("/tmp/viper_attacker_result.json")
        self._current_action = {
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
        self._strategy_impl = self._build_strategy(self.strategy)

    def sync_from_runtime_config(self) -> dict[str, Any]:
        from app.core.config import get_runtime_config

        runtime_config = get_runtime_config()
        agent_config = runtime_config.get("agent", {})
        if not isinstance(agent_config, dict):
            raise ValueError("runtime config field 'agent' must be an object")

        return self.set_mode(
            strategy=str(agent_config.get("attacker_strategy", "manual")),
            stealth_level=agent_config.get("stealth_level"),
        )

    def set_mode(self, strategy: str, stealth_level: int | None = None) -> dict[str, Any]:
        if strategy not in {"manual", "random", "idle"}:
            raise ValueError("strategy must be manual, random, or idle")

        self.strategy = strategy
        self.stealth_level = stealth_level
        self._strategy_impl = self._build_strategy(strategy)
        return self.get_mode()

    def get_mode(self) -> dict[str, Any]:
        return {
            "strategy": self.strategy,
            "stealth_level": self.stealth_level,
        }

    def resolve_stealth_level(self, requested_level: int | None = None) -> int:
        if requested_level is not None:
            return requested_level
        if self.stealth_level is not None:
            return self.stealth_level
        return random.randint(1, 3)

    def build_action_space(self) -> list[dict[str, Any]]:
        return build_action_space_from_hosts(get_hosts())

    def choose_random_action(self) -> dict[str, Any]:
        action_space = self.build_action_space()
        return self._strategy_impl.generate_action(action_space=action_space, state=None).to_dict()

    def generate_action(self) -> AttackerAction:
        action_space = self.build_action_space()
        return self._strategy_impl.generate_action(action_space=action_space, state=None)

    def execute_action(self, action: AttackerAction, requested_stealth_level: int | None = None) -> dict[str, Any]:
        return self.start_action(action=action, requested_stealth_level=requested_stealth_level)

    def start_action(self, action: AttackerAction, requested_stealth_level: int | None = None) -> dict[str, Any]:
        self.refresh_status()
        if self._current_action["status"] == "running":
            raise RuntimeError("An action is already running")

        validated_action = action.validate()
        stealth_level = self.resolve_stealth_level(requested_stealth_level)

        if self._result_path.exists():
            self._result_path.unlink()

        command = [
            sys.executable,
            "-m",
            "app.agent.worker",
            json.dumps(validated_action.to_dict()),
            str(stealth_level),
            str(self._result_path),
        ]

        self._current_process = subprocess.Popen(
            command,
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=os.environ.copy(),
        )

        self.latest_action = validated_action
        self._current_action.update({
            "status": "running",
            "action": validated_action.action_type,
            "started_at": _utc_now(),
            "finished_at": None,
            "detail": "",
            "steps": [],
            "pid": self._current_process.pid,
            "returncode": None,
            "latest_action": validated_action.to_dict(),
        })

        return self.get_status()

    def refresh_status(self) -> dict[str, Any]:
        if self._current_process is None:
            return self._enrich_status()

        returncode = self._current_process.poll()
        if returncode is None:
            return self._enrich_status()

        self._current_action["returncode"] = returncode
        self._current_action["finished_at"] = _utc_now()

        if self._result_path.exists():
            try:
                result = json.loads(self._result_path.read_text(encoding="utf-8"))
                self._current_action["status"] = result.get("status", "completed")
                self._current_action["detail"] = result.get("detail", "")
                self._current_action["steps"] = result.get("steps", [])
            except json.JSONDecodeError:
                self._current_action["status"] = "failed"
                self._current_action["detail"] = "Invalid action result file"
        elif returncode == 0:
            self._current_action["status"] = "completed"
            self._current_action["detail"] = "Action completed without result file"
        else:
            self._current_action["status"] = "failed"
            self._current_action["detail"] = f"Action failed with return code {returncode}"

        self._current_process = None
        return self._enrich_status()

    def get_status(self) -> dict[str, Any]:
        return self.refresh_status()

    def abort_current_action(self) -> dict[str, Any]:
        self.refresh_status()
        if self._current_process is None:
            return self._enrich_status()

        self._current_action["status"] = "aborting"
        self._current_action["detail"] = "Abort requested"

        try:
            os.killpg(self._current_process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass

        deadline = time.time() + 2.0
        while time.time() < deadline:
            if self._current_process.poll() is not None:
                break
            time.sleep(0.1)

        if self._current_process.poll() is None:
            try:
                os.killpg(self._current_process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

        self._current_process.wait(timeout=2)
        self._current_action["status"] = "aborted"
        self._current_action["finished_at"] = _utc_now()
        self._current_action["returncode"] = self._current_process.returncode
        self._current_action["detail"] = "Action process killed"
        self._current_process = None
        return self._enrich_status()

    def run_action(self, action: AttackerAction, stealth_level: int) -> dict[str, Any]:
        validated_action = action.validate()
        action_func, kwargs = resolve_action_call(validated_action, stealth_level)
        return action_func(**kwargs)

    def _enrich_status(self) -> dict[str, Any]:
        status = dict(self._current_action)
        status["duration_seconds"] = _calculate_duration(
            started_at=status.get("started_at"),
            finished_at=status.get("finished_at"),
        )
        status["strategy"] = self.strategy
        status["stealth_level"] = self.stealth_level
        status["latest_action"] = self.latest_action.to_dict() if self.latest_action is not None else None
        return status

    @staticmethod
    def _build_strategy(name: str) -> AttackerStrategy:
        from app.agent.strategy import build_strategy

        if name == "manual":
            return build_strategy("idle")
        return build_strategy(name)


_AGENT = AttackerAgent()


def get_attacker_agent() -> AttackerAgent:
    return _AGENT


def resolve_action_call(action: AttackerAction, stealth_level: int) -> tuple[Any, dict[str, Any]]:
    validated_action = action.validate()
    action_type = validated_action.action_type

    if action_type == "idle":
        return idle.execute, {}
    if action_type == "scan_network":
        return scan_network.execute, {"host_id": "all", "stealth_level": stealth_level}
    if action_type == "scan_host":
        return scan_host.execute, {
            "host_id": validated_action.target_host,
            "stealth_level": stealth_level,
        }
    if action_type == "exploit_host":
        return exploit_host.execute, {
            "host_id": validated_action.target_host,
            "stealth_level": stealth_level,
        }
    if action_type == "inspect_host":
        return inspect_host.execute, {
            "host_id": validated_action.target_host,
            "stealth_level": stealth_level,
        }
    if action_type == "tamper_process":
        return tamper_process.execute, {
            "host_id": validated_action.target_host,
            "process_id": validated_action.target_process,
            "stealth_level": stealth_level,
        }
    raise ValueError(f"Unsupported action: {action_type}")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_time(value: str | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromisoformat(value)


def _calculate_duration(started_at: str | None, finished_at: str | None) -> float | None:
    started = _parse_time(started_at)
    if started is None:
        return None

    finished = _parse_time(finished_at) if finished_at is not None else datetime.now(timezone.utc)
    if finished is None:
        return None
    return round((finished - started).total_seconds(), 6)


def _as_optional_string(value: object) -> str | None:
    if value is None:
        return None
    raw = str(value)
    return raw if raw else None
