import random
import socket

import requests


def http_index_probe(host_ip: str) -> None:
    try:
        requests.get(
            f"http://{host_ip}/",
            timeout=3,
        )
    except requests.RequestException:
        pass


def http_invalid_probe(host_ip: str) -> None:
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
            f"http://{host_ip}{path}",
            timeout=3,
        )
    except requests.RequestException:
        pass


def tcp_banner_probe(host_ip: str, port: int) -> None:
    try:
        sock = socket.create_connection(
            (host_ip, port),
            timeout=3,
        )

        sock.sendall(b"\r\n")
        sock.recv(128)

    except OSError:
        pass

    finally:
        try:
            sock.close()
        except Exception:
            pass


def modbus_probe(host_ip: str, port: int = 502) -> None:
    try:
        sock = socket.create_connection(
            (host_ip, port),
            timeout=3,
        )

        sock.sendall(
            b"\x00\x01\x00\x00\x00\x06\x01\x03\x00\x00\x00\x01"
        )

        sock.recv(256)

    except OSError:
        pass

    finally:
        try:
            sock.close()
        except Exception:
            pass