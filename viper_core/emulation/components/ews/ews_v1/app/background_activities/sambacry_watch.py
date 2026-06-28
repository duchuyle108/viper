#!/usr/bin/env python3

import time
from pathlib import Path


WATCH_DIR = Path("/srv/ews/projects")
LOG_FILE = Path("/var/log/ews_sambacry.log")
MARKER_FILE = Path("/tmp/ews_compromised")


def log(message: str) -> None:
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"{timestamp} {message}\n"

    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(line)

    print(line, end="")


def run_sambacry_watch_loop() -> None:
    WATCH_DIR.mkdir(parents=True, exist_ok=True)

    seen: set[Path] = set()

    log("SambaCry emulator started")

    while True:
        for path in WATCH_DIR.glob("*.so"):
            if path in seen:
                continue

            seen.add(path)
            log(f"SambaCry-like payload detected: {path}")

            MARKER_FILE.write_text(
                f"EWS compromise simulated via SMB upload: {path}\n",
                encoding="utf-8",
            )

        time.sleep(1)


def main() -> None:
    run_sambacry_watch_loop()


if __name__ == "__main__":
    main()
