import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

from app.common.errors import InvalidTopologyError
from app.common.utils import parse_json_object
from app.config.constants import (
    DEFAULT_BPF_FILTER,
    DEFAULT_LISTEN_IFACE,
    DEFAULT_SLICE_TIMEOUT_S,
)


@dataclass(frozen=True)
class WatcherSettings:
    listen_iface: str
    bpf_filter: Optional[str]
    slice_timeout_s: float
    subnets: Dict[str, str]
    hosts: Dict[str, Any]


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise InvalidTopologyError(f"Missing required ENV variable: {name}")
    return value


def load_settings() -> WatcherSettings:
    slice_timeout_s = float(os.getenv("SLICE_TIMEOUT_S", str(DEFAULT_SLICE_TIMEOUT_S)))
    if slice_timeout_s <= 0:
        raise InvalidTopologyError("SLICE_TIMEOUT_S must be greater than zero")

    bpf_filter = os.getenv("BPF_FILTER", DEFAULT_BPF_FILTER)
    if bpf_filter.strip().lower() in {"", "none", "null"}:
        bpf_filter = None

    return WatcherSettings(
        listen_iface=os.getenv("LISTEN_IFACE", DEFAULT_LISTEN_IFACE),
        bpf_filter=bpf_filter,
        slice_timeout_s=slice_timeout_s,
        subnets=parse_json_object(_required_env("SUBNETS_JSON"), "SUBNETS_JSON"),
        hosts=parse_json_object(_required_env("HOSTS_JSON"), "hostS_JSON"),
    )