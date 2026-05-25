from typing import Any, Mapping

from viper_core.agents.common.interfaces import Policy
from viper_core.agents.common.metrics import EvaluationResult, compute_reward_statistics


class Evaluator:
    def __init__(
        self,
        episodes_per_env: int = 10,
        confidence_interval_percentage: float = 95.0,
    ):
        if episodes_per_env <= 0:
            raise ValueError("episodes_per_env must be positive.")
        self.episodes_per_env = episodes_per_env
        self.confidence_interval_percentage = confidence_interval_percentage

    def evaluate(
        self,
        policy: Policy,
        envs: Mapping[str, Any],
        timestep: int,
        deterministic: bool = True,
    ) -> list[EvaluationResult]:
        results: list[EvaluationResult] = []

        for env_name, env in envs.items():
            rewards = [
                self._run_episode(env, policy, deterministic)
                for _ in range(self.episodes_per_env)
            ]

            results.append(
                EvaluationResult(
                    env_name=env_name,
                    timestep=timestep,
                    reward_statistics=compute_reward_statistics(
                        rewards,
                        confidence_interval_percentage=self.confidence_interval_percentage,
                    ),
                )
            )

        return results

    def _run_episode(self, env: Any, policy: Policy, deterministic: bool) -> float:
        reset_result = env.reset()
        observation = reset_result[0] if isinstance(reset_result, tuple) else reset_result

        done = False
        total_reward = 0.0

        while not done:
            action = policy.predict(observation, deterministic=deterministic)
            step_result = env.step(action)

            if len(step_result) == 5:
                observation, reward, terminated, truncated, _info = step_result
                done = terminated or truncated
            else:
                observation, reward, done, _info = step_result

            total_reward += float(reward)

        return total_reward
