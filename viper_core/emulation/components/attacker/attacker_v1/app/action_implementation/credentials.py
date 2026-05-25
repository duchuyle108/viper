import random
from pathlib import Path

from app.core.stealth import get_stealth_profile


def load_credentials_from_file(path: str) -> list[dict]:
    credential_path = Path(path)

    if not credential_path.exists():
        return []

    credentials = []

    for line in credential_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        if ":" not in line:
            continue

        username, password = line.split(":", 1)

        credentials.append({
            "username": username.strip(),
            "password": password.strip(),
        })

    return credentials


def load_random_credential_pool(
    base_credentials: list[dict],
    stealth_level: int,
) -> list[dict]:
    profile = get_stealth_profile(stealth_level)

    credential_files = profile["credential_files"][:]
    random.shuffle(credential_files)

    credentials = list(base_credentials)

    for path in credential_files:
        credentials.extend(load_credentials_from_file(path))

    random.shuffle(credentials)

    limit = profile["bruteforce_attempts"]

    return credentials[:limit]