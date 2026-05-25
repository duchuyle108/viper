from app.core.config import HOSTS


def get_hosts() -> list[dict]:
    return HOSTS


def get_host(host_id: str) -> dict:
    for host in HOSTS:
        if host["id"] == host_id:
            return host

    raise ValueError(
        f"Unknown host: {host_id}"
    )