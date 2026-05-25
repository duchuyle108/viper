import random
import time

from behaviours.ews import run_ews_behaviour
from behaviours.hmi import run_hmi_behaviour
from common.logging import log_info, log_turn_start, log_turn_end
from models import ActionResult, ClientConfig
from selection import choose_host


class ClientEngine:
    def __init__(self, config: ClientConfig) -> None:
        self.config = config
        self.turn = 0

        seed = config.randomness.seed
        if seed is None:
            seed = time.time_ns()

        random.seed(seed)
        log_info(f"client={config.client_id} status=started seed={seed}")

    def run_forever(self) -> None:
        while True:
            sleep_seconds = self._next_sleep_seconds()
            time.sleep(sleep_seconds)

            self.turn += 1

            host = choose_host(self.config.hosts)

            log_turn_start(
                client_id=self.config.client_id,
                turn=self.turn,
                sleep_seconds=sleep_seconds,
                target_id=host.id,
                target_type=host.type,
            )

            result = self._run_host_behaviour(host)

            log_turn_end(
                client_id=self.config.client_id,
                turn=self.turn,
                target_id=result.target_id,
                target_type=result.target_type,
                ok=result.ok,
                detail=result.detail,
            )

    def _next_sleep_seconds(self) -> float:
        rate_per_second = self.config.randomness.lambda_per_minute / 60
        return random.expovariate(rate_per_second)

    def _run_host_behaviour(self, host) -> ActionResult:
        min_actions = self.config.randomness.min_actions_per_turn
        max_actions = self.config.randomness.max_actions_per_turn

        if host.type == "ews":
            return run_ews_behaviour(
                host,
                min_actions,
                max_actions,
                self.config.client_id,
                self.turn,
            )

        if host.type == "hmi":
            return run_hmi_behaviour(
                host,
                min_actions,
                max_actions,
                self.config.client_id,
                self.turn,
            )

        return ActionResult(
            action="unsupported",
            target_id=host.id,
            target_type=host.type,
            ok=False,
            detail="unsupported host type",
        )