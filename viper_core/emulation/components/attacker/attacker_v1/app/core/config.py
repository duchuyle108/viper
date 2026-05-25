import json
import os


def _load_json_env(
    name: str,
    default,
):
    raw = os.getenv(name)

    if raw is None or raw.strip() == "":
        return default

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in environment variable: {name}"
        ) from exc


ATTACKER_ID = os.getenv(
    "ATTACKER_ID",
    "attacker-1",
)

ATTACKER_STRATEGY = os.getenv(
    "ATTACKER_STRATEGY",
    "manual",
)

ATTACKER_STEALTH_LEVEL = (
    int(os.getenv("ATTACKER_STEALTH_LEVEL"))
    if os.getenv("ATTACKER_STEALTH_LEVEL")
    else None
)

HOSTS = _load_json_env(
    "HOSTS_JSON",
    [],
)

TARGET_NETWORKS = _load_json_env(
    "TARGET_NETWORKS_JSON",
    [],
)

ACTION_TIMEOUT_SECONDS = int(
    os.getenv(
        "ACTION_TIMEOUT_SECONDS",
        "30",
    )
)

API_HOST = os.getenv(
    "API_HOST",
    "0.0.0.0",
)

API_PORT = int(
    os.getenv(
        "API_PORT",
        "9000",
    )
)


CREDS_DIR = os.getenv(
    "CREDS_DIR",
    "/app/app/data/creds",
)

LOG_LEVEL = os.getenv(
    "LOG_LEVEL",
    "INFO",
)

RANDOM_SEED = (
    int(os.getenv("RANDOM_SEED"))
    if os.getenv("RANDOM_SEED")
    else None
)

CLEANUP_TMP_FILES = (
    os.getenv(
        "CLEANUP_TMP_FILES",
        "true",
    ).lower() == "true"
)

HYDRA_DEFAULT_TIMEOUT = int(
    os.getenv(
        "HYDRA_DEFAULT_TIMEOUT",
        "15",
    )
)

NMAP_DEFAULT_TIMEOUT = int(
    os.getenv(
        "NMAP_DEFAULT_TIMEOUT",
        "20",
    )
)