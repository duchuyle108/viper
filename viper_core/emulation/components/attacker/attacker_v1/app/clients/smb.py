import socket


def smb_probe(
    host: str,
    port: int,
) -> bool:
    try:
        sock = socket.create_connection(
            (host, port),
            timeout=5,
        )

        sock.sendall(b"\x00\x00\x00\x85")
        return True

    except OSError:
        return False

    finally:
        try:
            sock.close()
        except Exception:
            pass


def pseudo_smb_upload(
    host: str,
    port: int,
    payload: bytes,
) -> bool:
    try:
        sock = socket.create_connection(
            (host, port),
            timeout=5,
        )

        sock.settimeout(5)

        chunk_size = 4096

        for index in range(0, len(payload), chunk_size):
            sock.sendall(payload[index:index + chunk_size])

        return True

    except OSError:
        return False

    finally:
        try:
            sock.close()
        except Exception:
            pass