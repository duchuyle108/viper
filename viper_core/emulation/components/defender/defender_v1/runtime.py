# runtime.py
from __future__ import annotations

import argparse
import json
import os
from typing import Any, Dict, Optional

import uvicorn

from defender import Defender, DefenderConfig
from rest_api import RestAPI, RestAPIConfig


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


def _load_supervisory_host_ips() -> Dict[str, str]:
    raw = os.getenv("SUPERVISORY_HOST_IPS_JSON", "{}")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid SUPERVISORY_HOST_IPS_JSON: {e}") from e

    if not isinstance(data, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in data.items()):
        raise ValueError("SUPERVISORY_HOST_IPS_JSON must be a JSON object: {\"host\": \"ip\", ...}")
    return data


def parse_args() -> argparse.Namespace:
    # Optional overrides for debugging
    p = argparse.ArgumentParser()
    p.add_argument("--iface")
    p.add_argument("--enterprise-subnet")
    p.add_argument("--supervisory-subnet")
    p.add_argument("--control-subnet")
    p.add_argument("--bpf-filter")
    p.add_argument("--slice-timeout-s", type=float)
    p.add_argument("--api-host")
    p.add_argument("--api-port", type=int)
    p.add_argument("--log-level")
    return p.parse_args()


def main() -> None:
    args = parse_args()

    cfg = DefenderConfig(
        listen_iface=args.iface or _env("DEFENDER_IFACE", "eth1"),
        enterprise_subnet=args.enterprise_subnet or _env("ENTERPRISE_SUBNET", "10.10.10.0/24"),
        supervisory_subnet=args.supervisory_subnet or _env("SUPERVISORY_SUBNET", "10.10.20.0/24"),
        control_subnet=args.control_subnet or _env("CONTROL_SUBNET", "10.10.30.0/24"),
        bpf_filter=args.bpf_filter or _env("BPF_FILTER", "ip"),
        slice_timeout_s=args.slice_timeout_s if args.slice_timeout_s is not None else float(_env("SLICE_TIMEOUT_S", "0.25")),
    )

    api_cfg = RestAPIConfig(
        host=args.api_host or _env("API_HOST", "0.0.0.0"),
        port=args.api_port if args.api_port is not None else int(_env("API_PORT", "8080")),
    )

    supervisory_host_ips = _load_supervisory_host_ips()

    defender = Defender(cfg=cfg, supervisory_host_ips=supervisory_host_ips)
    api = RestAPI(defender=defender, cfg=api_cfg)

    uvicorn.run(api.app, host=api_cfg.host, port=api_cfg.port, log_level=(args.log_level or _env("LOG_LEVEL", "info")))

if __name__ == "__main__":
    main()