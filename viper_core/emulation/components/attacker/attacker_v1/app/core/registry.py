from copy import deepcopy
from typing import Any

from app.core.config import get_runtime_config, merge_runtime_config_updates


def _get_supervisory_hosts() -> dict[str, dict[str, Any]]:
    runtime_config = get_runtime_config()
    hosts = runtime_config.get("supervisory_hosts", {})
    if not isinstance(hosts, dict):
        raise ValueError("runtime config field 'supervisory_hosts' must be an object")
    return hosts



def _normalise_host(host_id: str, host: dict[str, Any]) -> dict[str, Any]:
    item = deepcopy(host)
    item.setdefault("id", host_id)

    if "http_username" in item and "http_password" in item and item.get("type") == "hmi":
        item.setdefault(
            "http_credentials",
            [{"username": item["http_username"], "password": item["http_password"]}],
        )

    if "ssh_username" in item and "ssh_password" in item:
        item.setdefault(
            "ssh_credentials",
            [{"username": item["ssh_username"], "password": item["ssh_password"]}],
        )

    if "telnet_username" in item and "telnet_password" in item:
        item.setdefault(
            "telnet_credentials",
            [{"username": item["telnet_username"], "password": item["telnet_password"]}],
        )

    return item



def get_hosts() -> list[dict[str, Any]]:
    return [_normalise_host(host_id, host) for host_id, host in _get_supervisory_hosts().items()]



def set_hosts(hosts: dict[str, dict[str, Any]]) -> None:
    if not isinstance(hosts, dict):
        raise ValueError("supervisory_hosts must be an object")
    merge_runtime_config_updates({"supervisory_hosts": deepcopy(hosts)})



def get_host(host_id: str) -> dict[str, Any]:
    hosts = _get_supervisory_hosts()
    if host_id not in hosts:
        raise ValueError(f"Unknown host: {host_id}")
    return _normalise_host(host_id, hosts[host_id])
