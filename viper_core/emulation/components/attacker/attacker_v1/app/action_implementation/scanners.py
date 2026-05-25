import random
import re
import socket
import subprocess

import requests

from app.core.stealth import get_stealth_profile


def nmap_host_scan(
    host_ip: str,
    stealth_level: int,
) -> dict:
    profile = get_stealth_profile(stealth_level)

    ports = select_host_scan_ports(profile)

    command = [
        "nmap",
        profile["nmap_timing"],
        "-p",
        ",".join(str(port) for port in ports),
        *profile["nmap_extra_args"],
        host_ip,
    ]

    try:
        result = subprocess.run(
            command,
            timeout=profile["nmap_timeout_seconds"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )

    except subprocess.TimeoutExpired:
        return {
            "open_ports": [],
            "services": {},
            "os_hint": "timeout",
            "scanned_ports": ports,
            "raw_output": "",
        }

    output = f"{result.stdout}\n{result.stderr}"

    return {
        "open_ports": parse_open_ports(output),
        "services": parse_services(output),
        "os_hint": parse_os_hint(output),
        "scanned_ports": ports,
        "raw_output": output,
    }


def select_host_scan_ports(profile: dict) -> list[int]:
    pool = list(dict.fromkeys(profile["host_scan_port_pool"]))
    required = profile.get("host_scan_required_ports", [])

    count = random.randint(
        profile["host_scan_ports_min"],
        profile["host_scan_ports_max"],
    )

    count = min(count, len(pool))

    selected = set(required)

    while len(selected) < count:
        selected.add(random.choice(pool))

    return sorted(selected)


def parse_open_ports(output: str) -> list[int]:
    open_ports = []

    for line in output.splitlines():
        match = re.search(r"^(\d+)/tcp\s+open", line)

        if match:
            open_ports.append(int(match.group(1)))

    return open_ports


def parse_services(output: str) -> dict[int, str]:
    services = {}

    for line in output.splitlines():
        match = re.search(r"^(\d+)/tcp\s+open\s+([^\s]+)", line)

        if match:
            services[int(match.group(1))] = match.group(2)

    return services


def parse_os_hint(output: str) -> str:
    for line in output.splitlines():
        if line.startswith("OS details:"):
            return line.replace("OS details:", "").strip()

    for line in output.splitlines():
        if line.startswith("Running:"):
            return line.replace("Running:", "").strip()

    return "unknown"


def http_probe(host_ip: str, port: int) -> None:
    try:
        requests.get(
            f"http://{host_ip}:{port}/",
            timeout=5,
        )
    except requests.RequestException:
        pass


def http_login_probe(host_ip: str, port: int) -> None:
    try:
        requests.get(
            f"http://{host_ip}:{port}/login",
            timeout=5,
        )
    except requests.RequestException:
        pass


def http_api_probe(host_ip: str, port: int) -> None:
    try:
        requests.get(
            f"http://{host_ip}:{port}/api/tanks",
            timeout=5,
        )
    except requests.RequestException:
        pass


def http_invalid_probe(host_ip: str, port: int) -> None:
    path = random.choice([
        "/admin",
        "/debug",
        "/config",
        "/status",
        "/robots.txt",
        "/wp-login.php",
    ])

    try:
        requests.get(
            f"http://{host_ip}:{port}{path}",
            timeout=5,
        )
    except requests.RequestException:
        pass


def tcp_connect_probe(host_ip: str, port: int) -> bool:
    try:
        sock = socket.create_connection(
            (host_ip, port),
            timeout=2,
        )
        return True

    except OSError:
        return False

    finally:
        try:
            sock.close()
        except Exception:
            pass


def banner_grab(host_ip: str, port: int) -> str:
    sock = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM,
    )

    sock.settimeout(2.0)

    try:
        sock.connect((host_ip, port))
        sock.sendall(b"\r\n")

        data = sock.recv(128)

        return data.decode(errors="ignore")

    except OSError:
        return ""

    finally:
        sock.close()


def reverse_dns_probe(host_ip: str) -> str:
    try:
        return socket.gethostbyaddr(host_ip)[0]
    except OSError:
        return ""


def service_noise_probe(host_ip: str, ports: list[int]) -> None:
    if not ports:
        return

    port = random.choice(ports)

    try:
        banner_grab(host_ip, port)
    except OSError:
        pass