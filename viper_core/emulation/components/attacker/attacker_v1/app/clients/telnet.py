import socket


def try_telnet_login(
    host: str,
    port: int,
    username: str,
    password: str,
) -> bool:
    try:
        sock = socket.create_connection(
            (host, port),
            timeout=5,
        )

        sock.settimeout(5)

        _read_some(sock)
        sock.sendall(username.encode() + b"\n")

        _read_some(sock)
        sock.sendall(password.encode() + b"\n")

        response = _read_some(sock).lower()

        return (
            b"incorrect" not in response
            and b"failed" not in response
            and b"login" not in response
        )

    except OSError:
        return False

    finally:
        try:
            sock.close()
        except Exception:
            pass


def _read_some(sock: socket.socket) -> bytes:
    try:
        return sock.recv(1024)
    except socket.timeout:
        return b""