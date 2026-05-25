from typing import Any, Dict

from app.config.settings import WatcherSettings
from app.watcher.classifier import PacketClassifier
from app.watcher.collector import PacketCollector
from app.watcher.state import WatcherState
from app.watcher.statistics import TrafficStatistics
from app.watcher.topology import Topology


class Watcher:
    def __init__(self, settings: WatcherSettings) -> None:
        self.settings = settings
        self.topology = Topology(settings.subnets, settings.hosts)
        self.classifier = PacketClassifier(self.topology)
        self.statistics = TrafficStatistics(
            supervisory_host_names=self.topology.get_supervisory_host_names(),
            plc_names=self.topology.get_plc_names(),
        )
        self.state = WatcherState()

        self.collector = PacketCollector(
            listen_iface=settings.listen_iface,
            classifier=self.classifier,
            statistics=self.statistics,
            bpf_filter=settings.bpf_filter,
            slice_timeout_s=settings.slice_timeout_s,
        )

    def status(self) -> Dict[str, Any]:
        state = self.state.status()

        return {
            "ok": True,
            "running": state["running"],
            "rounds_started": state["rounds_started"],
            "started_at_monotonic": state["started_at_monotonic"],
            "config": {
                "listen_iface": self.settings.listen_iface,
                "bpf_filter": self.settings.bpf_filter,
                "slice_timeout_s": self.settings.slice_timeout_s,
                "subnets": self.settings.subnets,
                "host_count": len(self.topology.hosts_by_name),
            },
        }

    def start_collecting(self) -> Dict[str, Any]:
        restarted = self.state.status()["running"]

        if restarted:
            self.collector.stop()
            self.state.force_stop()

        started = self.state.start()
        self.statistics.reset()
        self.collector.start()

        return {
            "ok": True,
            "started": True,
            "restarted": restarted,
            "round": started.round_id,
        }

    def stop_collecting(self) -> Dict[str, Any]:
        self.collector.stop()
        observation = self.statistics.snapshot()
        duration_s = self.state.stop()
        self.statistics.reset()

        return {
            "ok": True,
            "duration_s": duration_s,
            "observation": observation,
        }