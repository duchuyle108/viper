import random
from collections import defaultdict

import numpy as np

from viper_core.agents.common.interfaces import Agent

from .config import MonteCarloValueIterationConfig
from .policy import MonteCarloValueIterationPolicy


class MonteCarloValueIterationAgent(Agent):
    def __init__(
        self,
        config: MonteCarloValueIterationConfig,
    ):
        if config.num_episodes <= 0:
            raise ValueError("num_episodes must be positive")
        if not 0.0 <= config.gamma <= 1.0:
            raise ValueError("gamma must be in [0, 1]")
        if config.epsilon_start < 0.0 or config.epsilon_end < 0.0:
            raise ValueError("epsilon values must be non-negative")
        if config.observation_bin_width <= 0.0:
            raise ValueError("observation_bin_width must be positive")
        self.config = config
        self._random = random.Random(config.seed)

    def train(self, train_envs: dict[str, object]) -> MonteCarloValueIterationPolicy:
        if not train_envs:
            raise ValueError("train_envs must not be empty")

        env_names = tuple(train_envs.keys())
        first_env = train_envs[env_names[0]]
        action_count = int(first_env.action_space.n)
        q_sums: dict[tuple[int, ...], list[float]] = defaultdict(
            lambda: [0.0] * action_count
        )
        q_counts: dict[tuple[int, ...], list[int]] = defaultdict(
            lambda: [0] * action_count
        )
        q_table: dict[tuple[int, ...], list[float]] = {}

        for episode_idx in range(self.config.num_episodes):
            env_name = env_names[episode_idx % len(env_names)]
            env = train_envs[env_name]
            epsilon = self._epsilon_for_episode(episode_idx)
            trajectory = self._run_episode(
                env=env,
                q_table=q_table,
                epsilon=epsilon,
            )

            discounted_return = 0.0
            for state_key, action, reward in reversed(trajectory):
                discounted_return = reward + self.config.gamma * discounted_return
                q_sums[state_key][action] += discounted_return
                q_counts[state_key][action] += 1
                q_table[state_key] = [
                    q_sums[state_key][action_idx] / q_counts[state_key][action_idx]
                    if q_counts[state_key][action_idx] > 0
                    else 0.0
                    for action_idx in range(action_count)
                ]

            if (episode_idx + 1) % 100 == 0 or episode_idx == 0:
                episode_return = sum(reward for _, _, reward in trajectory)
                print(
                    f"[MCVI] episode={episode_idx + 1}/{self.config.num_episodes} "
                    f"env={env_name} epsilon={epsilon:.4f} return={episode_return:.4f} "
                    f"states={len(q_table)}"
                )

        policy = MonteCarloValueIterationPolicy(
            q_table=q_table,
            observation_bin_width=self.config.observation_bin_width,
            default_action=self.config.default_action,
        )
        if self.config.model_checkpoint_dir is not None:
            checkpoint_path = self.config.model_checkpoint_dir / "mc_value_iteration_policy.json"
            policy.save(checkpoint_path)
            print(f"Saved checkpoint: {checkpoint_path}")
        return policy

    def _run_episode(
        self,
        *,
        env,
        q_table: dict[tuple[int, ...], list[float]],
        epsilon: float,
    ) -> list[tuple[tuple[int, ...], int, float]]:
        observation, _info = env.reset()
        terminated = False
        truncated = False
        trajectory: list[tuple[tuple[int, ...], int, float]] = []

        while not (terminated or truncated):
            state_key = MonteCarloValueIterationPolicy.observation_to_key(
                observation=observation,
                observation_bin_width=self.config.observation_bin_width,
            )
            action = self._select_action(
                state_key=state_key,
                q_table=q_table,
                action_count=int(env.action_space.n),
                epsilon=epsilon,
            )
            observation, reward, terminated, truncated, _info = env.step(action)
            trajectory.append((state_key, action, float(reward)))

        return trajectory

    def _select_action(
        self,
        *,
        state_key: tuple[int, ...],
        q_table: dict[tuple[int, ...], list[float]],
        action_count: int,
        epsilon: float,
    ) -> int:
        if self._random.random() < epsilon or state_key not in q_table:
            return self._random.randrange(action_count)

        action_values = q_table[state_key]
        max_value = max(action_values)
        best_actions = [
            action_idx
            for action_idx, value in enumerate(action_values)
            if value == max_value
        ]
        return self._random.choice(best_actions)

    def _epsilon_for_episode(self, episode_idx: int) -> float:
        if self.config.num_episodes == 1:
            return self.config.epsilon_end
        fraction = episode_idx / (self.config.num_episodes - 1)
        return self.config.epsilon_start + (
            self.config.epsilon_end - self.config.epsilon_start
        ) * fraction
