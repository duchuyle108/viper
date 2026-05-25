import urllib.request
import urllib.error


def http_get(
    host: str,
    port: int,
    path: str,
    timeout_seconds: int = 10,
) -> tuple[bool, str]:
    url = f"http://{host}:{port}{path}"

    try:
        with urllib.request.urlopen(url, timeout=timeout_seconds) as response:
            status = response.status
    except urllib.error.URLError as exc:
        return False, str(exc)[:120]

    if 200 <= status < 400:
        return True, f"status={status}"

    return False, f"status={status}"