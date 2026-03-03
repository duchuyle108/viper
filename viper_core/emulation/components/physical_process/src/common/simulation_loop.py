# src/common/simulation_loop.py
from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Optional

from src.base_process.base_process import BaseProcess

log = logging.getLogger(__name__)


def start_simulation_loop(
    process: BaseProcess,
    lock: Optional[threading.RLock] = None,
    stop_event: Optional[threading.Event] = None,
    on_tick: Optional[Callable[[], None]] = None,
) -> threading.Thread:
    """
    Starts a daemon thread calling process.tick() every process.meta.time_interval seconds.

    Option A wiring:
      - If `on_tick` is provided, it is executed once per tick (typically: modbus_server.publish_sensors()).
      - If `lock` is provided, both tick() and on_tick() run under the same lock to keep state consistent.

    Uses monotonic scheduling to reduce drift.
    If `stop_event` is provided, loop exits when set.
    """
    dt_s = float(process.meta.time_interval)
    if dt_s <= 0:
        raise ValueError(f"process.meta.time_interval must be > 0, got {dt_s}")

    stop_event = stop_event or threading.Event()

    def _step() -> None:
        process.tick()
        if on_tick is not None:
            on_tick()

    def _loop() -> None:
        next_t = time.monotonic()
        while not stop_event.is_set():
            next_t += dt_s

            try:
                if lock is None:
                    _step()
                else:
                    with lock:
                        _step()
            except Exception:
                # If tick() or on_tick() fails once, don't silently kill the loop.
                log.exception("Exception in simulation loop (tick/on_tick); continuing")

            sleep_for = next_t - time.monotonic()
            if sleep_for > 0:
                stop_event.wait(timeout=sleep_for)
            else:
                next_t = time.monotonic()

    t = threading.Thread(target=_loop, daemon=True, name="simulation_loop")
    t.start()
    return t
