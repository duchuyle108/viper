import csv
import json
import os
from abc import ABC, abstractmethod
from math import isfinite
from pathlib import Path

from viper_core.agents.common.metrics import UpdateEnvRecord


class MetricWriter(ABC):
    @abstractmethod
    def write(self, records: list[UpdateEnvRecord]) -> None:
        raise NotImplementedError


class CSVMetricWriter(MetricWriter):
    def __init__(self, path: Path, fsync: bool = False):
        self.path = path
        self.fsync = fsync
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fieldnames: list[str] | None = None

    @staticmethod
    def _as_float_or_nan(value: float) -> float:
        numeric = float(value)
        return numeric if isfinite(numeric) else float("nan")

    @staticmethod
    def _as_rounded_float_or_nan(value: float) -> float:
        numeric = float(value)
        if not isfinite(numeric):
            return float("nan")
        return round(numeric, 2)

    def _build_fieldnames(self, env_names: list[str]) -> list[str]:
        fields = [
            "update_index",
            "timestep",
            "elapsed_seconds",
            "episodes_total",
            "mean_reward_over_envs",
            "std_reward_over_envs",
            "mean_episode_length_over_envs",
        ]

        for env_name in env_names:
            fields.extend(
                [
                    f"episodes__{env_name}",
                    f"mean_reward__{env_name}",
                    f"std_reward__{env_name}",
                    f"confidence_interval_percentage__{env_name}",
                    f"ci_low__{env_name}",
                    f"ci_high__{env_name}",
                    f"min_reward__{env_name}",
                    f"max_reward__{env_name}",
                    f"mean_episode_length__{env_name}",
                ]
            )

        return fields

    def _build_row(self, records: list[UpdateEnvRecord]) -> dict[str, float | int | str]:
        env_sorted_records = sorted(records, key=lambda item: item.env_name)
        env_names = [record.env_name for record in env_sorted_records]

        if self._fieldnames is None:
            self._fieldnames = self._build_fieldnames(env_names)

        update_index = env_sorted_records[0].update_index
        timestep = env_sorted_records[0].timestep
        elapsed_seconds = env_sorted_records[0].elapsed_seconds

        episodes_total = sum(record.episodes for record in env_sorted_records)

        finite_mean_rewards = [
            float(record.mean_reward)
            for record in env_sorted_records
            if isfinite(float(record.mean_reward))
        ]
        finite_std_rewards = [
            float(record.std_reward)
            for record in env_sorted_records
            if isfinite(float(record.std_reward))
        ]
        finite_lengths = [
            float(record.mean_episode_length)
            for record in env_sorted_records
            if isfinite(float(record.mean_episode_length))
        ]

        row: dict[str, float | int | str] = {
            "update_index": update_index,
            "timestep": timestep,
            "elapsed_seconds": round(elapsed_seconds, 2),
            "episodes_total": episodes_total,
            "mean_reward_over_envs": (
                round(sum(finite_mean_rewards) / len(finite_mean_rewards), 2)
                if finite_mean_rewards
                else float("nan")
            ),
            "std_reward_over_envs": (
                round(sum(finite_std_rewards) / len(finite_std_rewards), 2)
                if finite_std_rewards
                else float("nan")
            ),
            "mean_episode_length_over_envs": (
                round(sum(finite_lengths) / len(finite_lengths), 2)
                if finite_lengths
                else float("nan")
            ),
        }

        for record in env_sorted_records:
            env_name = record.env_name
            row[f"episodes__{env_name}"] = record.episodes
            row[f"mean_reward__{env_name}"] = self._as_rounded_float_or_nan(
                record.mean_reward
            )
            row[f"std_reward__{env_name}"] = self._as_rounded_float_or_nan(
                record.std_reward
            )
            row[f"confidence_interval_percentage__{env_name}"] = self._as_rounded_float_or_nan(
                record.confidence_interval_percentage
            )
            row[f"ci_low__{env_name}"] = self._as_rounded_float_or_nan(record.ci_low)
            row[f"ci_high__{env_name}"] = self._as_rounded_float_or_nan(record.ci_high)
            row[f"min_reward__{env_name}"] = self._as_rounded_float_or_nan(
                record.min_reward
            )
            row[f"max_reward__{env_name}"] = self._as_rounded_float_or_nan(
                record.max_reward
            )
            row[f"mean_episode_length__{env_name}"] = self._as_rounded_float_or_nan(
                record.mean_episode_length
            )

        return row

    def write(self, records: list[UpdateEnvRecord]) -> None:
        if not records:
            return

        file_exists = self.path.exists()
        row = self._build_row(records)

        with self.path.open(mode="a", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=self._fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(row)

            file.flush()
            if self.fsync:
                os.fsync(file.fileno())


class JSONLMetricWriter(MetricWriter):
    def __init__(self, path: Path, fsync: bool = False):
        self.path = path
        self.fsync = fsync
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, records: list[UpdateEnvRecord]) -> None:
        if not records:
            return

        with self.path.open("a") as file:
            for record in records:
                payload = {
                    "update_index": record.update_index,
                    "timestep": record.timestep,
                    "elapsed_seconds": record.elapsed_seconds,
                    "env_name": record.env_name,
                    "episodes": record.episodes,
                    "mean_reward": record.mean_reward,
                    "std_reward": record.std_reward,
                    "confidence_interval_percentage": record.confidence_interval_percentage,
                    "ci_low": record.ci_low,
                    "ci_high": record.ci_high,
                    "min_reward": record.min_reward,
                    "max_reward": record.max_reward,
                    "mean_episode_length": record.mean_episode_length,
                }
                file.write(json.dumps(payload))
                file.write("\n")

            file.flush()
            if self.fsync:
                os.fsync(file.fileno())


class ConsoleMetricWriter(MetricWriter):
    def write(self, records: list[UpdateEnvRecord]) -> None:
        if not records:
            return

        env_sorted_records = sorted(records, key=lambda item: item.env_name)
        base = env_sorted_records[0]

        episodes_total = sum(record.episodes for record in env_sorted_records)
        finite_mean_rewards = [
            float(record.mean_reward)
            for record in env_sorted_records
            if isfinite(float(record.mean_reward))
        ]
        finite_std_rewards = [
            float(record.std_reward)
            for record in env_sorted_records
            if isfinite(float(record.std_reward))
        ]
        finite_lengths = [
            float(record.mean_episode_length)
            for record in env_sorted_records
            if isfinite(float(record.mean_episode_length))
        ]

        mean_reward_over_envs = (
            sum(finite_mean_rewards) / len(finite_mean_rewards)
            if finite_mean_rewards
            else float("nan")
        )
        std_reward_over_envs = (
            sum(finite_std_rewards) / len(finite_std_rewards)
            if finite_std_rewards
            else float("nan")
        )
        mean_length_over_envs = (
            sum(finite_lengths) / len(finite_lengths)
            if finite_lengths
            else float("nan")
        )

        parts = [
            f"[update={base.update_index:04d}]",
            f"t={base.timestep}",
            f"elapsed={base.elapsed_seconds:.2f}s",
            f"episodes_total={episodes_total}",
            f"mean_over_envs={mean_reward_over_envs:.2f}",
            f"std_over_envs={std_reward_over_envs:.2f}",
            f"len_over_envs={mean_length_over_envs:.2f}",
        ]

        for record in env_sorted_records:
            parts.append(
                (
                    f"{record.env_name}:ep={record.episodes},"
                    f"mean={record.mean_reward:.2f},"
                    f"std={record.std_reward:.2f},"
                    f"ci{record.confidence_interval_percentage:.0f}="
                    f"[{record.ci_low:.2f},{record.ci_high:.2f}],"
                    f"len={record.mean_episode_length:.2f}"
                )
            )

        print(" | ".join(parts))


class MultiMetricWriter(MetricWriter):
    def __init__(self, writers: list[MetricWriter]):
        self.writers = writers

    def write(self, records: list[UpdateEnvRecord]) -> None:
        for writer in self.writers:
            writer.write(records)
