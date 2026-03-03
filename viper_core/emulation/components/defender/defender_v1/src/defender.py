# defender.py
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

from observation_collector import ObservationCollector


@dataclass(frozen=True)
class DefenderConfig:
    listen_iface: str = "eth1"
    enterprise_subnet: str = "10.10.10.0/24"
    supervisory_subnet: str = "10.10.20.0/24"
    control_subnet: str = "10.10.30.0/24"
    bpf_filter: Optional[str] = "ip"  # ignore VLAN for now
    slice_timeout_s: float = 0.25


class Defender:
    def __init__(self, cfg: DefenderConfig, supervisory_host_ips: Dict[str, str]) -> None:
        self.cfg = cfg
        self._collector = ObservationCollector(
            listen_iface=cfg.listen_iface,
            enterprise_subnet=cfg.enterprise_subnet,
            supervisory_subnet=cfg.supervisory_subnet,
            control_subnet=cfg.control_subnet,
            supervisory_host_ips=supervisory_host_ips,
            bpf_filter=cfg.bpf_filter,
            slice_timeout_s=cfg.slice_timeout_s,
        )

        self._lock = threading.Lock()
        self._running = False
        self._t0: Optional[float] = None
        self._steps_started = 0

    def status(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "running": self._running,
                "steps_started": self._steps_started,
                "window_started_monotonic": self._t0,
            }

    def start_step(self) -> Dict[str, Any]:
        with self._lock:
            if self._running:
                raise RuntimeError("already_running")
            self._running = True
            self._t0 = time.monotonic()
            self._steps_started += 1

        # Fresh window
        self._collector.start_collection()
        return {"ok": True, "started": True}

    def stop_step(self) -> Dict[str, Any]:
        with self._lock:
            if not self._running:
                raise RuntimeError("not_running")
            t0 = self._t0

        self._collector.stop_collection()
        obs = self._collector.get_observation(stop=False, reset=True)

        t1 = time.monotonic()
        duration_s = (t1 - t0) if t0 is not None else None

        with self._lock:
            self._running = False
            self._t0 = None

        return {"ok": True, "duration_s": duration_s, "observation": obs}