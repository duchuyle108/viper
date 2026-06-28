import random

import requests


def build_base_url(host_ip: str, http_port: int) -> str:
    return f"http://{host_ip}:{http_port}"


def login(
    session: requests.Session,
    host_ip: str,
    http_port: int,
    credentials: list[dict],
) -> bool:
    for credential in credentials:
        try:
            response = session.post(
                f"{build_base_url(host_ip, http_port)}/login",
                data={
                    "username": credential["username"],
                    "password": credential["password"],
                },
                timeout=5,
                allow_redirects=False,
            )
        except requests.RequestException:
            continue

        if response.status_code in {302, 303}:
            return True

    return False


def visit_login_page(host_ip: str, http_port: int) -> None:
    try:
        requests.get(
            f"{build_base_url(host_ip, http_port)}/login",
            timeout=5,
        )
    except requests.RequestException:
        pass


def visit_dashboard(
    host_ip: str,
    http_port: int,
    credentials: list[dict],
) -> None:
    session = requests.Session()
    login(session, host_ip, http_port, credentials)

    try:
        session.get(
            f"{build_base_url(host_ip, http_port)}/",
            timeout=5,
        )
    except requests.RequestException:
        pass


def visit_tank_api(
    host_ip: str,
    http_port: int,
    credentials: list[dict],
) -> None:
    session = requests.Session()
    login(session, host_ip, http_port, credentials)

    try:
        session.get(
            f"{build_base_url(host_ip, http_port)}/api/tanks",
            timeout=5,
        )
    except requests.RequestException:
        pass


def probe_invalid_page(host_ip: str, http_port: int) -> None:
    path = random.choice([
        "/admin",
        "/config",
        "/debug",
        "/status",
        "/robots.txt",
        "/wp-login.php",
        "/../../etc/passwd",
    ])

    try:
        requests.get(
            f"{build_base_url(host_ip, http_port)}{path}",
            timeout=5,
        )
    except requests.RequestException:
        pass


def probe_sql_login(host_ip: str, http_port: int) -> None:
    payloads = [
        "' OR '1'='1",
        "admin' --",
        "' OR 1=1 --",
    ]

    for payload in payloads:
        try:
            requests.post(
                f"{build_base_url(host_ip, http_port)}/login",
                data={
                    "username": payload,
                    "password": payload,
                },
                timeout=5,
                allow_redirects=False,
            )
        except requests.RequestException:
            pass


def probe_sql_parameters(
    host_ip: str,
    http_port: int,
    plc_id: str,
    credentials: list[dict],
) -> None:
    session = requests.Session()
    login(session, host_ip, http_port, credentials)

    try:
        session.post(
            f"{build_base_url(host_ip, http_port)}/plcs/{plc_id}/parameters",
            data={
                "min_level": "' OR 1=1 --",
                "max_level": "100",
            },
            timeout=5,
            allow_redirects=False,
        )
    except requests.RequestException:
        pass


def probe_path_traversal(host_ip: str, http_port: int) -> None:
    paths = [
        "/../../etc/passwd",
        "/static/../../etc/passwd",
        "/api/../../etc/passwd",
    ]

    for path in paths:
        try:
            requests.get(
                f"{build_base_url(host_ip, http_port)}{path}",
                timeout=5,
            )
        except requests.RequestException:
            pass


def probe_debug_paths(host_ip: str, http_port: int) -> None:
    paths = [
        "/debug",
        "/admin",
        "/config",
        "/status",
        "/metrics",
        "/api/debug",
    ]

    for path in paths:
        try:
            requests.get(
                f"{build_base_url(host_ip, http_port)}{path}",
                timeout=5,
            )
        except requests.RequestException:
            pass


def change_parameters(
    host_ip: str,
    http_port: int,
    plc_id: str,
    credentials: list[dict],
) -> bool:
    session = requests.Session()

    if not login(session, host_ip, http_port, credentials):
        return False

    min_level = random.randint(10, 40)
    max_level = random.randint(60, 90)

    try:
        response = session.post(
            f"{build_base_url(host_ip, http_port)}/plcs/{plc_id}/parameters",
            data={
                "min_level": min_level,
                "max_level": max_level,
            },
            timeout=5,
            allow_redirects=False,
        )
    except requests.RequestException:
        return False

    return response.status_code in {302, 303}