import threading
from ipaddress import IPv4Network, ip_address, ip_network
from typing import Any, Dict, List, Optional

from scapy.all import sniff  # type: ignore
from scapy.layers.inet import IP  # type: ignore


class ObservationCollector:
    """
    Threaded packet observation collector with prompt stop.

    Inputs:
      - listen_iface: interface to sniff (e.g., 'eth1')
      - enterprise/supervisory/control subnets
      - supervisory_host_ips: dict {hostname: ip} (IPs mutable; hostnames fixed)
      - bpf_filter: optional libpcap filter for performance

    Required API:
      - reset()
      - update_supervisory_host_ips()
      - get_observation()  (optionally stop/reset)
    """

    def __init__(
        self,
        listen_iface: str,
        enterprise_subnet: str,
        supervisory_subnet: str,
        control_subnet: str,
        supervisory_host_ips: Dict[str, str],  # {hostname: ip}
        bpf_filter: Optional[str] = None,
        slice_timeout_s: float = 0.25,
    ) -> None:
        if slice_timeout_s <= 0:
            raise ValueError("slice_timeout_s must be > 0")

        self.listen_iface = listen_iface
        self.enterprise_net: IPv4Network = ip_network(enterprise_subnet)
        self.supervisory_net: IPv4Network = ip_network(supervisory_subnet)
        self.control_net: IPv4Network = ip_network(control_subnet)

        # Fixed supervisory host identities and canonical ordering
        self._supervisory_host_ips: Dict[str, str] = dict(supervisory_host_ips)  # copy
        self._supervisory_hosts: List[str] = list(self._supervisory_host_ips.keys())  # fixed order

        # reverse lookup: ip -> hostname
        self._ip_to_supervisory_host: Dict[str, str] = {}
        self._rebuild_supervisory_ip_index()

        self._bpf_filter = bpf_filter
        self._slice_timeout_s = slice_timeout_s

        # threading primitives
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._running = False

        self.reset()

    # ----------------------------
    # Control plane
    # ----------------------------
    def start_collection(self) -> None:
        """
        Reset counters and start capture thread.
        Call at timestep start (Defender).
        """
        with self._lock:
            if self._running:
                raise RuntimeError("ObservationCollector already running")
            self._running = True
            self._stop_event.clear()

        self.reset()
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop_collection(self, join_timeout: float = 5.0) -> None:
        """
        Stop capture thread. Prompt stop bounded by slice_timeout_s.
        """
        with self._lock:
            if not self._running:
                return
            self._stop_event.set()

        if self._thread is not None:
            self._thread.join(timeout=join_timeout)

        with self._lock:
            self._running = False
            self._thread = None

    # ----------------------------
    # Required API
    # ----------------------------
    def reset(self) -> None:
        """Zero counters (observation window starts anew)."""
        with self._lock:
            # Global E<->S
            self._es_pkts_total = 0
            self._es_bytes_total = 0
            self._e_to_s_pkts = 0
            self._e_to_s_bytes = 0
            self._s_to_e_pkts = 0
            self._s_to_e_bytes = 0

            # Local per supervisory host (keyed by hostname)
            self._sup_es_pkts = {h: 0 for h in self._supervisory_hosts}
            self._sup_es_bytes = {h: 0 for h in self._supervisory_hosts}
            self._sup_s_to_e_pkts = {h: 0 for h in self._supervisory_hosts}
            self._sup_s_to_e_bytes = {h: 0 for h in self._supervisory_hosts}
            self._sup_e_to_s_pkts = {h: 0 for h in self._supervisory_hosts}
            self._sup_e_to_s_bytes = {h: 0 for h in self._supervisory_hosts}

    def update_supervisory_host_ips(self, new_ips_by_host: Dict[str, str]) -> None:
        """
        Update IPs for supervisory hosts. Hostnames must already exist.
        Unspecified hosts keep current IPs.
        """
        with self._lock:
            for host, ip_str in new_ips_by_host.items():
                if host not in self._supervisory_host_ips:
                    raise KeyError(f"Unknown supervisory host: {host}")
                ip_address(ip_str)  # validate
                self._supervisory_host_ips[host] = ip_str
            self._rebuild_supervisory_ip_index()

    def get_observation(self, stop: bool = False, reset: bool = False) -> Dict[str, Any]:
        """
        Return observation accumulated since last reset().

        Args:
          stop: if True, stop capture before snapshotting (timestep end use-case)
          reset: if True, reset counters after snapshotting
        """
        if stop:
            self.stop_collection()

        with self._lock:
            local = []
            for host in self._supervisory_hosts:
                local.append({
                    "host": host,
                    "ip": self._supervisory_host_ips[host],
                    "es_pkts": self._sup_es_pkts[host],
                    "es_bytes": self._sup_es_bytes[host],
                    "s_to_e_pkts": self._sup_s_to_e_pkts[host],
                    "s_to_e_bytes": self._sup_s_to_e_bytes[host],
                    "e_to_s_pkts": self._sup_e_to_s_pkts[host],
                    "e_to_s_bytes": self._sup_e_to_s_bytes[host],
                })

            obs = {
                "global": {
                    "es_pkts_total": self._es_pkts_total,
                    "es_bytes_total": self._es_bytes_total,
                    "e_to_s_pkts": self._e_to_s_pkts,
                    "e_to_s_bytes": self._e_to_s_bytes,
                    "s_to_e_pkts": self._s_to_e_pkts,
                    "s_to_e_bytes": self._s_to_e_bytes,
                },
                "supervisory_hosts": list(self._supervisory_hosts),  # explicit order
                "local": local,
            }

        if reset:
            self.reset()

        return obs

    # ----------------------------
    # Internal capture loop
    # ----------------------------
    def _rebuild_supervisory_ip_index(self) -> None:
        # If two hosts share an IP, last one wins; avoid that config.
        self._ip_to_supervisory_host = {
            ip: host for host, ip in self._supervisory_host_ips.items()
        }

    def _capture_loop(self) -> None:
        while not self._stop_event.is_set():
            sniff(
                iface=self.listen_iface,
                prn=self._consume,
                store=False,
                timeout=self._slice_timeout_s,  # guarantees periodic wake-up
                filter=self._bpf_filter,
            )

    def _consume(self, pkt: Any) -> None:
        if not pkt.haslayer(IP):
            return
        ip = pkt[IP]
        src, dst = ip.src, ip.dst
        plen = len(pkt)

        try:
            src_in_e = ip_address(src) in self.enterprise_net
            dst_in_e = ip_address(dst) in self.enterprise_net
            src_in_s = ip_address(src) in self.supervisory_net
            dst_in_s = ip_address(dst) in self.supervisory_net
        except ValueError:
            return

        # only enterprise<->supervisory crossings
        if not ((src_in_e and dst_in_s) or (src_in_s and dst_in_e)):
            return

        with self._lock:
            # global
            self._es_pkts_total += 1
            self._es_bytes_total += plen
            if src_in_e and dst_in_s:
                self._e_to_s_pkts += 1
                self._e_to_s_bytes += plen
            else:
                self._s_to_e_pkts += 1
                self._s_to_e_bytes += plen

            # local per supervisory host (exact IP match)
            src_sup = self._ip_to_supervisory_host.get(src)
            dst_sup = self._ip_to_supervisory_host.get(dst)

            # enterprise -> supervisory host
            if src_in_e and dst_sup is not None:
                h = dst_sup
                self._sup_es_pkts[h] += 1
                self._sup_es_bytes[h] += plen
                self._sup_e_to_s_pkts[h] += 1
                self._sup_e_to_s_bytes[h] += plen

            # supervisory host -> enterprise
            if dst_in_e and src_sup is not None:
                h = src_sup
                self._sup_es_pkts[h] += 1
                self._sup_es_bytes[h] += plen
                self._sup_s_to_e_pkts[h] += 1
                self._sup_s_to_e_bytes[h] += plen