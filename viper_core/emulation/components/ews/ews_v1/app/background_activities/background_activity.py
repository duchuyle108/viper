#!/usr/bin/env python3

import random
import subprocess
import time

from app.core.config import get_lambda_per_min
from app.plcctl.inventory import load_plcs


def poisson_sleep(lambda_per_min: float) -> None:
    if lambda_per_min <= 0:
        time.sleep(60)
        return

    mean_seconds = 60.0 / lambda_per_min
    sleep_seconds = random.expovariate(1.0 / mean_seconds)

    time.sleep(sleep_seconds)


def run_action(plc_id: int, action: list[str]) -> None:
    cmd = ["plcctl", *action[:1], str(plc_id), *action[1:]]

    print(f"[background] running: {' '.join(cmd)}", flush=True)

    try:
        subprocess.run(
            cmd,
            timeout=30,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print(f"[background] timeout: {' '.join(cmd)}", flush=True)


def run_background_activity_loop() -> None:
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
        f"[background] started background activity lambda_per_min={get_lambda_per_min()}",
        flush=True,
    )

    while True:
        lambda_per_min = get_lambda_per_min()
        poisson_sleep(lambda_per_min)

        plcs = load_plcs()

        if not plcs:
            print("[background] no PLCs configured", flush=True)
            continue

        n_actions = random.randint(1, 4)
        for _ in range(n_actions):
            plc_id = random.randrange(len(plcs))
            action = random.choice(actions)
            run_action(plc_id, action)


def main() -> None:
    run_background_activity_loop()


if __name__ == "__main__":
    main()
