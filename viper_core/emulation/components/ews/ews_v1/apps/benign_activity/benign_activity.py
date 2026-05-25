#!/usr/bin/env python3

import json
import os
import random
import subprocess
import time
from pathlib import Path


PLCS_FILE = Path("/home/engineer/.config/openplc/plcs.json")


def load_plcs() -> list[dict]:
    with PLCS_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def poisson_sleep(lambda_per_min: float) -> None:
    if lambda_per_min <= 0:
        time.sleep(60)
        return

    mean_seconds = 60.0 / lambda_per_min
    sleep_seconds = random.expovariate(1.0 / mean_seconds)

    time.sleep(sleep_seconds)


def run_action(plc_id: int, action: list[str]) -> None:
    cmd = ["plcctl", *action[:1], str(plc_id), *action[1:]]

    print(f"[benign] running: {' '.join(cmd)}", flush=True)

    try:
        subprocess.run(
            cmd,
            timeout=30,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print(f"[benign] timeout: {' '.join(cmd)}", flush=True)


def main() -> None:
    lambda_per_min = float(os.getenv("LAMBDA_PER_MIN", "1.0"))

    actions = [
        ["web", "dashboard"],
        ["web", "programs"],
        ["web", "monitoring"],
        ["web", "settings"],
        ["web", "start-if-stopped"],
        ["modbus"],
        ["modbus", "all"],
        ["modbus", "hr"],
        ["modbus", "ir"],
        ["modbus", "coil"],
    ]

    print(
        f"[benign] started with lambda_per_min={lambda_per_min}",
        flush=True,
    )

    while True:
        poisson_sleep(lambda_per_min)

        plcs = load_plcs()

        if not plcs:
            print("[benign] no PLCs configured", flush=True)
            continue

        # Randomly select a number of actions to take:
        n_actions = random.randint(1, 4)
        for _ in range(n_actions):
            plc_id = random.randrange(len(plcs))
            action = random.choice(actions)

            run_action(plc_id, action)


if __name__ == "__main__":
    main()