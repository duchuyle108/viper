import threading
from typing import Any, Optional

from scapy.all import sniff
from scapy.layers.inet import IP

from app.watcher.classifier import PacketClassifier
from app.watcher.statistics import TrafficStatistics


class PacketCollector:
    def __init__(
        self,
        listen_iface: str,
        classifier: PacketClassifier,
        statistics: TrafficStatistics,
        bpf_filter: Optional[str],
        slice_timeout_s: float,
    ) -> None:
        self.listen_iface = listen_iface
        self.classifier = classifier
        self.statistics = statistics
        self.bpf_filter = bpf_filter
        self.slice_timeout_s = slice_timeout_s

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._running = False

    def start(self) -> None:
        with self._lock:
            if self._running:
                return

            self._running = True
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._capture_loop, daemon=True)
            self._thread.start()

    def stop(self, join_timeout_s: float = 5.0) -> None:
        with self._lock:
            if not self._running:
                return

            self._stop_event.set()
            thread = self._thread

        if thread is not None:
            thread.join(timeout=join_timeout_s)

        with self._lock:
            self._running = False
            self._thread = None

    def _capture_loop(self) -> None:
        while not self._stop_event.is_set():
            sniff(
                iface=self.listen_iface,
                filter=self.bpf_filter,
                prn=self._consume,
                store=False,
                timeout=self.slice_timeout_s,
            )

    def _consume(self, pkt: Any) -> None:
        if not pkt.haslayer(IP):
            return

        ip_layer = pkt[IP]
        events = self.classifier.classify(ip_layer.src, ip_layer.dst)

        if events:
            self.statistics.observe(events, byte_count=len(pkt))