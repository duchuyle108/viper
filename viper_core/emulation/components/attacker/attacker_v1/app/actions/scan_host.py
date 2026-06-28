import random

from app.action_implementation import scanners
from app.core.registry import get_host
from app.core.stealth import get_stealth_profile
from app.utils.randomisation import random_subset


SCAN_NOISE_ACTIONS = [
    "http_probe",
    "http_login_probe",
    "http_api_probe",
    "http_invalid_probe",
    "banner_grab",
    "tcp_connect_probe",
    "reverse_dns_probe",
    "service_noise_probe",
]

def build_plan(stealth_level: int) -> list[str]:
    profile = get_stealth_profile(stealth_level)

    plan = random_subset(
        SCAN_NOISE_ACTIONS,
        profile["host_scan_actions_min"],
        profile["host_scan_actions_max"],
    )

    plan.insert(0, "nmap_host_scan")

    return plan


def execute(
    host_id: str,
    stealth_level: int,
) -> dict:
    host = get_host(host_id)

    host_ip = host["ip"]
    host_type = host["type"]
    http_port = host.get("http_port", 80)

    plan = build_plan(stealth_level)

    scanned_ports = []
    open_ports = []
    services = {}
    os_hint = "unknown"

    completed_steps = []

    for step in plan:
        if step == "nmap_host_scan":
            result = scanners.nmap_host_scan(
                host_ip=host_ip,
                stealth_level=stealth_level,
            )

            scanned_ports = result["scanned_ports"]
            open_ports = result["open_ports"]
            services = result["services"]
            os_hint = result["os_hint"]

        elif step == "http_probe":
            if host_type == "hmi":
                scanners.http_probe(host_ip, http_port)

        elif step == "http_login_probe":
            if host_type == "hmi":
                scanners.http_login_probe(host_ip, http_port)

        elif step == "http_api_probe":
            if host_type == "hmi":
                scanners.http_api_probe(host_ip, http_port)

        elif step == "http_invalid_probe":
            if host_type == "hmi":
                scanners.http_invalid_probe(host_ip, http_port)

        elif step == "banner_grab":
            for port in random.sample(
                open_ports,
                k=min(len(open_ports), 3),
            ):
                scanners.banner_grab(host_ip, port)

        elif step == "tcp_connect_probe":
            candidate_ports = open_ports or scanned_ports

            if candidate_ports:
                scanners.tcp_connect_probe(
                    host_ip,
                    random.choice(candidate_ports),
                )

        elif step == "reverse_dns_probe":
            scanners.reverse_dns_probe(host_ip)

        elif step == "service_noise_probe":
            scanners.service_noise_probe(
                host_ip,
                open_ports or scanned_ports,
            )

        completed_steps.append(step)

    return {
        "status": "completed",
        "detail": (
            f"Scanned {host_id}; "
            f"scanned_ports={scanned_ports}; "
            f"open_ports={open_ports}; "
            f"services={services}; "
            f"os_hint={os_hint}"
        ),
        "steps": completed_steps,
    }
