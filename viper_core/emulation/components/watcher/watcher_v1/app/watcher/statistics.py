import copy
import threading
from typing import Any, Dict, Iterable

from app.watcher.classifier import FlowEvent


def _empty_counter() -> Dict[str, int]:
    return {"packets": 0, "bytes": 0}


def _empty_flow_counter() -> Dict[str, Any]:
    return {
        "total": _empty_counter(),
        "directions": {},
    }


class TrafficStatistics:
    def __init__(
        self,
        supervisory_host_names: list[str],
        plc_names: list[str],
    ) -> None:
        self.supervisory_host_names = supervisory_host_names
        self.plc_names = plc_names
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._data: Dict[str, Dict[str, Any]] = {
                "main_statistics": {
                    "enterprise_supervisory": _empty_counter(),
                    "supervisory_hosts_enterprise": {
                        name: _empty_counter()
                        for name in self.supervisory_host_names
                    },
                    "plcs_supervisory": {
                        name: _empty_counter()
                        for name in self.plc_names
                    },
                },
                "extra_statistics": {
                    "subnet_flows": {},
                    "supervisory_host_enterprise_directional": {},
                    "plc_supervisory_directional": {},
                    "host_directional_flows": {},
                },
            }

    def observe(self, events: Iterable[FlowEvent], byte_count: int) -> None:
        with self._lock:
            for event in events:
                self._observe_main(event, byte_count)
                self._observe_extra(event, byte_count)

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return copy.deepcopy(self._data)

    def _observe_main(self, event: FlowEvent, byte_count: int) -> None:
        main = self._data["main_statistics"]

        if event.category == "main_enterprise_supervisory":
            self._increment_counter(main["enterprise_supervisory"], byte_count)
            return

        if event.category == "main_supervisory_host_enterprise":
            counter = main["supervisory_hosts_enterprise"].setdefault(
                event.key,
                _empty_counter(),
            )
            self._increment_counter(counter, byte_count)
            return

        if event.category == "main_plc_supervisory":
            counter = main["plcs_supervisory"].setdefault(
                event.key,
                _empty_counter(),
            )
            self._increment_counter(counter, byte_count)
            return

    def _observe_extra(self, event: FlowEvent, byte_count: int) -> None:
        extra = self._data["extra_statistics"]
        category = extra.setdefault(event.extra_category, {})
        flow = category.setdefault(event.key, _empty_flow_counter())

        self._increment_counter(flow["total"], byte_count)

        direction = flow["directions"].setdefault(event.direction, _empty_counter())
        self._increment_counter(direction, byte_count)

    def _increment_counter(self, counter: Dict[str, int], byte_count: int) -> None:
        counter["packets"] += 1
        counter["bytes"] += byte_count