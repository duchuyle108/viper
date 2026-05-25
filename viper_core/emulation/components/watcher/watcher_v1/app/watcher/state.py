import threading
import time
from dataclasses import dataclass
from typing import Optional

from app.common.errors import AlreadyCollectingError, NotCollectingError


@dataclass(frozen=True)
class CollectionStart:
    round_id: int
    started_at_monotonic: float


class WatcherState:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._running = False
        self._rounds_started = 0
        self._started_at_monotonic: Optional[float] = None

    def start(self) -> CollectionStart:
        with self._lock:
            if self._running:
                raise AlreadyCollectingError("already_collecting")

            self._running = True
            self._rounds_started += 1
            self._started_at_monotonic = time.monotonic()

            return CollectionStart(
                round_id=self._rounds_started,
                started_at_monotonic=self._started_at_monotonic,
            )

    def stop(self) -> Optional[float]:
        with self._lock:
            if not self._running:
                raise NotCollectingError("not_collecting")

            started_at = self._started_at_monotonic
            self._running = False
            self._started_at_monotonic = None

            if started_at is None:
                return None

            return time.monotonic() - started_at

    def status(self) -> dict:
        with self._lock:
            return {
                "running": self._running,
                "rounds_started": self._rounds_started,
                "started_at_monotonic": self._started_at_monotonic,
            }

    def force_stop(self) -> None:
        with self._lock:
            self._running = False
            self._started_at_monotonic = None