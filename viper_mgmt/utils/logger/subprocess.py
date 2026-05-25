import logging
import subprocess
from pathlib import Path
from typing import Optional


def run_cmd_stream_to_logger(
    logger: logging.Logger,
    cmd: list[str],
    cwd: Optional[Path] = None,
    env: Optional[dict[str, str]] = None,
) -> None:
    """
    Stream combined stdout/stderr to logger.info(...).
    """
    logger.info("RUN: %s", " ".join(cmd))

    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    assert proc.stdout is not None
    for line in proc.stdout:
        logger.info(line.rstrip("\n"))

    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"Command failed ({rc}): {' '.join(cmd)}")