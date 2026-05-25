from collections import defaultdict
from math import nan

from viper_core.agents.common.metrics import (
    UpdateEnvRecord,
    compute_mean,
    compute_reward_statistics,
)
from viper_core.agents.common.writers import MetricWriter


class TrainingMonitor:
    def __init__(
        self,
        writer: MetricWriter | None = None,
        confidence_interval_percentage: float = 95.0,
    ):
        self.writer = writer
        self.confidence_interval_percentage = confidence_interval_percentage
        self.reward_buffer: dict[str, list[float]] = defaultdict(list)
        self.length_buffer: dict[str, list[int]] = defaultdict(list)

    def record_episode(
        self,
        env_name: str,
        episode_reward: float,
        episode_length: int,
    ) -> None:
        self.reward_buffer[env_name].append(episode_reward)
        self.length_buffer[env_name].append(episode_length)

    def finalize_update(
        self,
        update_index: int,
        timestep: int,
        elapsed_seconds: float,
        env_names: list[str],
    ) -> list[UpdateEnvRecord]:
        records: list[UpdateEnvRecord] = []

        for env_name in env_names:
            rewards = self.reward_buffer.get(env_name, [])
            lengths = self.length_buffer.get(env_name, [])

            if rewards:
                stats = compute_reward_statistics(
                    rewards,
                    confidence_interval_percentage=self.confidence_interval_percentage,
                )
                record = UpdateEnvRecord(
                    update_index=update_index,
                    timestep=timestep,
                    elapsed_seconds=elapsed_seconds,
                    env_name=env_name,
                    episodes=stats.episodes,
                    mean_reward=stats.mean,
                    std_reward=stats.std,
                    confidence_interval_percentage=stats.confidence_interval_percentage,
                    ci_low=stats.ci_low,
                    ci_high=stats.ci_high,
                    min_reward=stats.min_reward,
                    max_reward=stats.max_reward,
                    mean_episode_length=compute_mean(lengths),
                )
            else:
                record = UpdateEnvRecord(
                    update_index=update_index,
                    timestep=timestep,
                    elapsed_seconds=elapsed_seconds,
                    env_name=env_name,
                    episodes=0,
                    mean_reward=nan,
                    std_reward=nan,
                    confidence_interval_percentage=self.confidence_interval_percentage,
                    ci_low=nan,
                    ci_high=nan,
                    min_reward=nan,
                    max_reward=nan,
                    mean_episode_length=nan,
                )
            records.append(record)

        if self.writer is not None:
            self.writer.write(records)

        self.reward_buffer.clear()
        self.length_buffer.clear()
        return records
