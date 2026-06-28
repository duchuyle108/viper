import subprocess
import tempfile
from pathlib import Path

from app.core.config import TARGET_SCAN_NETWORKS
from app.core.stealth import get_stealth_profile


def execute(host_id: str, stealth_level: int) -> dict:
    profile = get_stealth_profile(stealth_level)

    if not TARGET_SCAN_NETWORKS:
        return {
            "status": "completed",
            "detail": "No target networks configured",
            "steps": [],
        }

    completed_steps = []
    total_hosts_reported = 0
    total_open_services = 0

    for network in TARGET_SCAN_NETWORKS:
        result = scan_network(
            network=network,
            profile=profile,
        )

        total_hosts_reported += result["hosts_reported"]
        total_open_services += result["open_services"]

        completed_steps.append(
            f"nmap:{network}:hosts={result['hosts_reported']}:open_services={result['open_services']}"
        )

    return {
        "status": "completed",
        "detail": (
            f"Scanned {len(TARGET_SCAN_NETWORKS)} network(s); "
            f"hosts_reported={total_hosts_reported}; "
            f"open_services={total_open_services}"
        ),
        "steps": completed_steps,
    }


def scan_network(network: str, profile: dict) -> dict:
    command = build_nmap_command(
        network=network,
        profile=profile,
    )

    try:
        result = subprocess.run(
            command,
            timeout=profile["nmap_timeout_seconds"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )

        output = f"{result.stdout}\n{result.stderr}"

        return {
            "hosts_reported": count_hosts_reported(output),
            "open_services": count_open_services(output),
            "returncode": result.returncode,
        }

    except subprocess.TimeoutExpired:
        return {
            "hosts_reported": 0,
            "open_services": 0,
            "returncode": None,
        }


def build_nmap_command(network: str, profile: dict) -> list[str]:
    return [
        "nmap",
        profile["nmap_timing"],
        "-p",
        profile["nmap_ports"],
        *profile["nmap_extra_args"],
        network,
    ]


def count_hosts_reported(output: str) -> int:
    return sum(
        1
        for line in output.splitlines()
        if line.startswith("Nmap scan report for")
    )


def count_open_services(output: str) -> int:
    return sum(
        1
        for line in output.splitlines()
        if "/tcp" in line and "open" in line
    )
