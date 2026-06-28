import random
import time
from logging import Logger

from app.core.config import get_lambda_per_min, get_poll_interval_seconds
from app.services.process_service import load_processes, refresh_process_cache, write_process_controls


def polling_loop() -> None:
    while True:
        refresh_process_cache()
        time.sleep(get_poll_interval_seconds())


def background_activity_loop(logger: Logger) -> None:
    while True:
        lambda_per_min = get_lambda_per_min()
        if lambda_per_min <= 0:
            time.sleep(5)
            continue

        lambda_per_second = lambda_per_min / 60.0
        wait_time = random.expovariate(lambda_per_second)
        time.sleep(wait_time)

        processes = [process for process in load_processes() if process["type"] == "basic_water_tank"]
        if not processes:
            continue

        selected_processes = random.sample(processes, random.randint(1, len(processes)))
        for process_cfg in selected_processes:
            try:
                controls = {
                    "min_level": 30,
                    "max_level": 70,
                }
                write_process_controls(process_cfg, controls)
                logger.info(
                    "background_update process=%s min_level=%s max_level=%s",
                    process_cfg["name"],
                    controls["min_level"],
                    controls["max_level"],
                )
            except Exception as exc:
                logger.warning(
                    "background_update_failed process=%s error=%s",
                    process_cfg["name"],
                    exc,
                )
