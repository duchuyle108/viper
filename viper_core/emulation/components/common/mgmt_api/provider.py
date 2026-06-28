import json
import logging
import subprocess
from abc import ABC
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import APIRouter


class FeatureNotSupportedError(RuntimeError):
    pass


@dataclass(frozen=True)
class CommandResult:
    argv: list[str]
    returncode: int
    timed_out: bool
    stdout: str
    stderr: str


class MgmtProvider(ABC):
    component_name: str = "unknown"
    component_version: str = "0.0.0"
    logger_name: str | None = None

    @property
    def logger(self) -> logging.Logger:
        return logging.getLogger(self.logger_name or self.component_name)

    # Info
    def health(self) -> dict[str, Any]:
        return {"status": "ok"}

    def status(self) -> dict[str, Any]:
        return {"status": "ok"}

    def get_info(self) -> dict[str, Any]:
        return {
            "component_name": self.component_name,
            "component_version": self.component_version,
            "health": self.health(),
            "status": self.status(),
            "capabilities": self.get_capabilities(),
        }

    def get_capabilities(self) -> dict[str, Any]:
        return {
            "config": True,
            "network": True,
            "control": True,
            "debug": True,
            "agent": self.has_agent_api(),
            "command_exec": True,
        }

    def build_info_router(self) -> APIRouter:
        from .routes import create_info_router
        return create_info_router(self)

    # Config
    def get_common_config(self) -> dict[str, Any]:
        return {
            "values": {},
            "meta": {},
        }

    def update_common_config(self, updates: dict[str, Any]) -> dict[str, Any]:
        raise ValueError(f"runtime config updates are not supported: {list(updates.keys())}")

    def reset_common_config(self) -> dict[str, Any]:
        raise ValueError("runtime config reset is not supported for this component")

    def build_config_router(self) -> APIRouter:
        from .routes import create_config_router
        return create_config_router(self)

    # Network
    def get_interfaces(self) -> dict[str, Any]:
        result = self.execute_command(["ip", "-j", "addr"], timeout_s=5)
        if result.returncode != 0:
            raise RuntimeError(result.stderr or "failed to get interfaces")
        try:
            interfaces = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError("failed to parse interface output") from exc
        return {"interfaces": interfaces}

    def set_interface_ip(self, interface: str, cidr: str) -> dict[str, Any]:
        self.execute_command(["ip", "addr", "flush", "dev", interface], timeout_s=5)
        result = self.execute_command(["ip", "addr", "add", cidr, "dev", interface], timeout_s=5)
        if result.returncode != 0:
            raise RuntimeError(result.stderr or "failed to set interface IP")
        up_result = self.execute_command(["ip", "link", "set", interface, "up"], timeout_s=5)
        if up_result.returncode != 0:
            raise RuntimeError(up_result.stderr or "failed to bring interface up")
        return {"interface": interface, "cidr": cidr, "status": "ok"}

    def build_network_router(self) -> APIRouter:
        from .routes import create_network_router
        return create_network_router(self)

    # Control
    def restart_component(self) -> dict[str, Any]:
        return {
            "restarted": False,
            "pending_restart": True,
            "detail": "restart handler is not implemented for this component",
        }

    def disconnect_component(self, interfaces: list[str]) -> dict[str, Any]:
        return self._set_interfaces_link_state(interfaces=interfaces, state="down", action="disconnect")

    def reconnect_component(self, interfaces: list[str]) -> dict[str, Any]:
        return self._set_interfaces_link_state(interfaces=interfaces, state="up", action="reconnect")

    def reset_component(self) -> dict[str, Any]:
        return {
            "reset": False,
            "detail": "reset handler is not implemented for this component",
        }

    def build_control_router(self) -> APIRouter:
        from .routes import create_control_router
        return create_control_router(self)

    # Debug
    def build_debug_router(self, config: Any) -> APIRouter:
        from .routes import create_debug_router
        return create_debug_router(self, config)

    def execute_command(self, argv: list[str], timeout_s: int) -> CommandResult:
        try:
            completed = subprocess.run(
                argv,
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            return CommandResult(
                argv=argv,
                returncode=completed.returncode,
                timed_out=False,
                stdout=completed.stdout,
                stderr=completed.stderr,
            )
        except subprocess.TimeoutExpired as exc:
            return CommandResult(
                argv=argv,
                returncode=124,
                timed_out=True,
                stdout=exc.stdout or "",
                stderr=exc.stderr or "",
            )

    def read_logs(self, log_file_path: str, lines: int) -> dict[str, Any]:
        path = Path(log_file_path)
        if not path.exists():
            raise RuntimeError(f"log file not found: {log_file_path}")

        with path.open("r", encoding="utf-8", errors="replace") as handle:
            data = handle.readlines()

        tail = [line.rstrip("\n") for line in data[-lines:]]
        return {
            "log_file_path": str(path),
            "lines": tail,
            "line_count": len(tail),
        }

    def _set_interfaces_link_state(self, interfaces: list[str], state: str, action: str) -> dict[str, Any]:
        if not interfaces:
            raise ValueError("at least one interface is required")

        for interface in interfaces:
            result = self.execute_command(["ip", "link", "set", interface, state], timeout_s=5)
            if result.returncode != 0:
                raise RuntimeError(result.stderr or f"failed to {action} interface {interface}")

        return {
            "status": "ok",
            "action": action,
            "interfaces": interfaces,
        }

    # Agent
    def has_agent_api(self) -> bool:
        return False

    def get_agent_config(self) -> dict[str, Any]:
        raise FeatureNotSupportedError("agent config is not supported for this component")

    def get_agent_status(self) -> dict[str, Any]:
        raise FeatureNotSupportedError("agent status is not supported for this component")

    def act_on_agent(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        raise FeatureNotSupportedError("agent actions are not supported for this component")

    def build_agent_router(self) -> APIRouter | None:
        from .routes import create_agent_router
        return create_agent_router(self)
