import json
import os

from models import ClientConfig, Host, RandomnessConfig, require_str


def load_config() -> ClientConfig:
    client_id = os.getenv("CLIENT_ID", "client-unknown")

    raw_config = os.getenv("CLIENT_CONFIG_JSON")
    if not raw_config:
        raise ValueError("CLIENT_CONFIG_JSON is required")

    data = json.loads(raw_config)

    hosts = [_parse_host(item) for item in data.get("hosts", [])]
    if not hosts:
        raise ValueError("At least one host is required")

    lambda_per_minute = float(os.getenv("CLIENT_LAMBDA_PER_MINUTE", "0.2"))
    min_actions = int(os.getenv("CLIENT_MIN_ACTIONS_PER_TURN", "1"))
    max_actions = int(os.getenv("CLIENT_MAX_ACTIONS_PER_TURN", "4"))

    if lambda_per_minute <= 0:
        raise ValueError("CLIENT_LAMBDA_PER_MINUTE must be positive")

    if min_actions < 1:
        raise ValueError("CLIENT_MIN_ACTIONS_PER_TURN must be at least 1")

    if max_actions < min_actions:
        raise ValueError("CLIENT_MAX_ACTIONS_PER_TURN must be >= CLIENT_MIN_ACTIONS_PER_TURN")

    randomness = RandomnessConfig(
        seed=None,
        lambda_per_minute=lambda_per_minute,
        min_actions_per_turn=min_actions,
        max_actions_per_turn=max_actions,
    )

    return ClientConfig(
        client_id=client_id,
        hosts=hosts,
        randomness=randomness,
    )


def _parse_host(data: dict) -> Host:
    ports = data.get("ports", {})

    if "ssh_port" in data:
        ports["ssh"] = int(data["ssh_port"])

    if "http_port" in data:
        ports["http"] = int(data["http_port"])

    return Host(
        id=require_str(data, "id"),
        type=require_str(data, "type"),
        ip=require_str(data, "ip"),
        ports={str(key): int(value) for key, value in ports.items()},
        weight=float(data.get("weight", 1.0)),
        username=data.get("username"),
        password=data.get("password"),
        plc_count=int(data.get("plc_count", 1)),
    )