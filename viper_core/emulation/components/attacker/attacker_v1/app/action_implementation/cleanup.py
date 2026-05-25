import shutil
from pathlib import Path


COOKIE_PATHS = [
    Path("/tmp"),
    Path("/root"),
    Path("/app"),
]


def cleanup_cookies() -> None:
    patterns = [
        "*.cookie",
        "*.cookies",
        "cookies.txt",
        "*cookiejar*",
    ]

    for base_path in COOKIE_PATHS:
        if not base_path.exists():
            continue

        for pattern in patterns:
            for path in base_path.rglob(pattern):
                try:
                    if path.is_file() or path.is_symlink():
                        path.unlink()
                    elif path.is_dir():
                        shutil.rmtree(path)
                except OSError:
                    pass