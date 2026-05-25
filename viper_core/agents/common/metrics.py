from dataclasses import dataclass
from math import isfinite, sqrt
from statistics import NormalDist, median
from typing import Sequence, SupportsFloat


@dataclass(frozen=True)
class RewardStatistics:
    episodes: int
    mean: float
    std: float
    sem: float
    confidence_interval_percentage: float
    ci_low: float
    ci_high: float
    min_reward: float
    max_reward: float
    median_reward: float

    def as_dict(self) -> dict[str, float | int]:
        return {
            "episodes": self.episodes,
            "mean": self.mean,
            "std": self.std,
            "sem": self.sem,
            "confidence_interval_percentage": self.confidence_interval_percentage,
            "ci_low": self.ci_low,
            "ci_high": self.ci_high,
            "min_reward": self.min_reward,
            "max_reward": self.max_reward,
            "median_reward": self.median_reward,
        }


@dataclass(frozen=True)
class TrainingRecord:
    update_index: int
    timestep: int
    env_name: str
    reward_statistics: RewardStatistics
    mean_episode_length: float


@dataclass(frozen=True)
class EvaluationResult:
    env_name: str
    timestep: int
    reward_statistics: RewardStatistics


@dataclass(frozen=True)
class UpdateEnvRecord:
    update_index: int
    timestep: int
    elapsed_seconds: float
    env_name: str
    episodes: int
    mean_reward: float
    std_reward: float
    confidence_interval_percentage: float
    ci_low: float
    ci_high: float
    min_reward: float
    max_reward: float
    mean_episode_length: float


def compute_reward_statistics(
    rewards: list[float],
    confidence_interval_percentage: float = 95.0,
) -> RewardStatistics:
    validated_rewards = _validate_rewards(rewards)
    validated_ci = _validate_confidence_interval_percentage(
        confidence_interval_percentage
    )

    n = len(validated_rewards)
    mean = sum(validated_rewards) / n

    if n == 1:
        std = 0.0
    else:
        variance = sum((reward - mean) ** 2 for reward in validated_rewards) / (n - 1)
        std = variance ** 0.5

    sem = std / sqrt(n)
    z_score = _normal_two_sided_z_score(validated_ci)
    margin = z_score * sem

    return RewardStatistics(
        episodes=n,
        mean=mean,
        std=std,
        sem=sem,
        confidence_interval_percentage=validated_ci,
        ci_low=mean - margin,
        ci_high=mean + margin,
        min_reward=min(validated_rewards),
        max_reward=max(validated_rewards),
        median_reward=float(median(validated_rewards)),
    )


def compute_mean(values: Sequence[SupportsFloat]) -> float:
    if not values:
        raise ValueError("values cannot be empty.")

    validated_values = [float(value) for value in values]
    return sum(validated_values) / len(validated_values)


def _validate_rewards(rewards: Sequence[SupportsFloat]) -> list[float]:
    if not rewards:
        raise ValueError("Rewards cannot be empty.")

    validated_rewards = [float(reward) for reward in rewards]
    if not all(isfinite(reward) for reward in validated_rewards):
        raise ValueError("Rewards must contain only finite numeric values.")

    return validated_rewards


def _validate_confidence_interval_percentage(value: float) -> float:
    validated_value = float(value)

    if not isfinite(validated_value):
        raise ValueError("confidence_interval_percentage must be finite.")

    if validated_value <= 0.0 or validated_value >= 100.0:
        raise ValueError(
            "confidence_interval_percentage must be in the open interval (0, 100)."
        )

    return validated_value


def _normal_two_sided_z_score(confidence_interval_percentage: float) -> float:
    alpha = 1.0 - (confidence_interval_percentage / 100.0)
    quantile = 1.0 - alpha / 2.0
    return NormalDist().inv_cdf(quantile)
