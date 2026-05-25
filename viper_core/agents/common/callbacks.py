from pathlib import Path
from typing import Any, Mapping

from stable_baselines3.common.callbacks import BaseCallback

from viper_core.agents.common.evaluator import Evaluator
from viper_core.agents.common.metrics import EvaluationResult
from viper_core.agents.ppo.policy import PPOPolicy


class EvaluationCallback(BaseCallback):
    def __init__(
        self,
        eval_envs: Mapping[str, Any],
        evaluator: Evaluator,
        eval_freq: int,
        output_dir: Path | None = None,
        verbose: int = 0,
    ):
        super().__init__(verbose=verbose)

        if eval_freq <= 0:
            raise ValueError("eval_freq must be positive.")

        self.eval_envs = eval_envs
        self.evaluator = evaluator
        self.eval_freq = eval_freq
        self.output_dir = output_dir
        self.results: list[EvaluationResult] = []

    def _on_step(self) -> bool:
        if self.num_timesteps % self.eval_freq != 0:
            return True

        policy = PPOPolicy(self.model)
        results = self.evaluator.evaluate(
            policy=policy,
            envs=self.eval_envs,
            timestep=self.num_timesteps,
        )

        self.results.extend(results)
        return True