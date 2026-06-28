import time
from math import isfinite
from pathlib import Path
from typing import Any

from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.vec_env import DummyVecEnv
from torch import optim

from viper_core.agents.common.interfaces import (
    Agent,
)
from viper_core.agents.common.monitor import (
    TrainingMonitor,
)
from viper_core.agents.common.writers import (
    CSVMetricWriter,
    ConsoleMetricWriter,
    JSONLMetricWriter,
    MultiMetricWriter,
)
from viper_core.agents.ppo.config import (
    PPOConfig,
)
from viper_core.agents.ppo.policy import (
    PPOPolicy,
)


class PPOAgent(Agent):
    def __init__(
        self,
        config: PPOConfig,
        monitor: TrainingMonitor | None = None,
        policy_type: str = "MlpPolicy",
    ):
        self.config = config
        self.monitor = monitor if monitor is not None else self._build_default_monitor()
        if self.monitor is None and self.config.save_best_update:
            self.monitor = TrainingMonitor(
                writer=None,
                confidence_interval_percentage=self.config.confidence_interval_percentage,
            )
        self.policy_type = policy_type

    def _build_default_monitor(self) -> TrainingMonitor | None:
        writers = []

        if self.config.metrics_csv_path is not None:
            writers.append(
                CSVMetricWriter(
                    path=self.config.metrics_csv_path,
                    fsync=self.config.fsync_metrics,
                )
            )

        if self.config.metrics_jsonl_path is not None:
            writers.append(
                JSONLMetricWriter(
                    path=self.config.metrics_jsonl_path,
                    fsync=self.config.fsync_metrics,
                )
            )

        if self.config.print_metrics_to_cli:
            writers.append(ConsoleMetricWriter())

        if not writers:
            return None

        if len(writers) == 1:
            return TrainingMonitor(
                writer=writers[0],
                confidence_interval_percentage=self.config.confidence_interval_percentage,
            )

        return TrainingMonitor(
            writer=MultiMetricWriter(writers),
            confidence_interval_percentage=self.config.confidence_interval_percentage,
        )

    def train(
        self,
        train_envs: dict[str, Any],
    ) -> PPOPolicy:
        if not train_envs:
            raise ValueError("train_envs cannot be empty.")

        env_items = list(train_envs.items())
        env_names = [
            env_name
            for env_name, _env in env_items
        ]

        vec_env = DummyVecEnv([
            lambda env=env: env
            for _, env in env_items
        ])

        callback = None

        if self.monitor is not None or self._has_checkpointing():
            callback = _TrainingMonitorCallback(
                monitor=self.monitor,
                env_names=env_names,
                checkpoint_dir=self.config.model_checkpoint_dir,
                checkpoint_prefix=self.config.checkpoint_prefix,
                save_periodic_every_rollouts=self.config.save_periodic_every_rollouts,
                save_best_update=self.config.save_best_update,
            )

        policy_kwargs = self._build_policy_kwargs()

        model = PPO(
            policy=self.policy_type,
            env=vec_env,
            learning_rate=self.config.learning_rate,
            n_steps=self.config.n_steps,
            batch_size=self.config.batch_size,
            n_epochs=self.config.n_epochs,
            gamma=self.config.gamma,
            gae_lambda=self.config.gae_lambda,
            clip_range=self.config.clip_range,
            ent_coef=self.config.ent_coef,
            vf_coef=self.config.vf_coef,
            max_grad_norm=self.config.max_grad_norm,
            seed=self.config.seed,
            verbose=self.config.verbose,
            policy_kwargs=policy_kwargs,
            tensorboard_log=str(self.config.tensorboard_log)
            if self.config.tensorboard_log is not None
            else None,
        )

        model.learn(
            total_timesteps=self.config.total_timesteps,
            callback=callback,
        )

        return PPOPolicy(model)

    def _build_policy_kwargs(self) -> dict[str, Any] | None:
        policy_kwargs: dict[str, Any] = {}

        if self.config.mlp_hidden_layers is not None:
            net_arch = list(self.config.mlp_hidden_layers)

            if not net_arch:
                raise ValueError("mlp_hidden_layers cannot be empty.")

            if any((not isinstance(width, int)) or width <= 0 for width in net_arch):
                raise ValueError("mlp_hidden_layers must contain positive integers only.")

            policy_kwargs["net_arch"] = net_arch

        policy_kwargs["optimizer_class"] = self._resolve_optimizer_class()

        if self.config.optimizer_kwargs is not None:
            policy_kwargs["optimizer_kwargs"] = dict(self.config.optimizer_kwargs)

        return policy_kwargs if policy_kwargs else None

    def _resolve_optimizer_class(self):
        optimizer = self.config.optimizer.lower()

        if optimizer == "adam":
            return optim.Adam
        if optimizer == "adamw":
            return optim.AdamW
        if optimizer == "rmsprop":
            return optim.RMSprop
        if optimizer == "sgd":
            return optim.SGD

        raise ValueError(
            "Unsupported optimizer. Use one of: adam, adamw, rmsprop, sgd."
        )

    def _has_checkpointing(self) -> bool:
        return (
            self.config.save_periodic_every_rollouts is not None
            or self.config.save_best_update
        )


class _TrainingMonitorCallback(BaseCallback):
    def __init__(
        self,
        monitor: TrainingMonitor | None,
        env_names: list[str],
        checkpoint_dir: Path | None = None,
        checkpoint_prefix: str = "ppo",
        save_periodic_every_rollouts: int | None = None,
        save_best_update: bool = False,
    ):
        super().__init__()

        self.monitor = monitor
        self.env_names = env_names
        self.checkpoint_dir = checkpoint_dir
        self.checkpoint_prefix = checkpoint_prefix
        self.save_periodic_every_rollouts = save_periodic_every_rollouts
        self.save_best_update = save_best_update
        self.update_index = 0
        self.start_time = 0.0
        self.best_mean_reward = float("-inf")

        self.episode_rewards = [
            0.0
            for _ in env_names
        ]

        self.episode_lengths = [
            0
            for _ in env_names
        ]

    def _on_training_start(self) -> None:
        if self.save_periodic_every_rollouts is not None and self.save_periodic_every_rollouts <= 0:
            raise ValueError("save_periodic_every_rollouts must be a positive integer.")

        if self._should_save_any_checkpoint() and self.checkpoint_dir is None:
            raise ValueError("model_checkpoint_dir must be set when checkpoint saving is enabled.")

        if self.checkpoint_dir is not None:
            self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        if not self.checkpoint_prefix.strip():
            raise ValueError("checkpoint_prefix must be a non-empty string.")

        self.start_time = time.perf_counter()

    def _on_step(self) -> bool:
        rewards = self.locals["rewards"]
        dones = self.locals["dones"]

        for env_index, (reward, done) in enumerate(
            zip(rewards, dones)
        ):
            self.episode_rewards[env_index] += float(reward)

            self.episode_lengths[env_index] += 1

            if not done:
                continue

            if self.monitor is not None:
                self.monitor.record_episode(
                    env_name=self.env_names[env_index],
                    episode_reward=self.episode_rewards[env_index],
                    episode_length=self.episode_lengths[env_index],
                )

            self.episode_rewards[env_index] = 0.0
            self.episode_lengths[env_index] = 0

        return True

    def _on_rollout_end(self) -> None:
        self.update_index += 1
        elapsed_seconds = time.perf_counter() - self.start_time

        records = []
        if self.monitor is not None:
            records = self.monitor.finalize_update(
                update_index=self.update_index,
                timestep=self.num_timesteps,
                elapsed_seconds=elapsed_seconds,
                env_names=self.env_names,
            )

        self._maybe_save_periodic_checkpoint()
        self._maybe_save_best_checkpoint(records)

    def _should_save_any_checkpoint(self) -> bool:
        return (
            self.save_periodic_every_rollouts is not None
            or self.save_best_update
        )

    def _maybe_save_periodic_checkpoint(self) -> None:
        if self.save_periodic_every_rollouts is None:
            return

        if self.update_index % self.save_periodic_every_rollouts != 0:
            return

        if self.checkpoint_dir is None:
            return

        path = (
            self.checkpoint_dir
            / f"{self.checkpoint_prefix}_update_{self.update_index:06d}.zip"
        )
        self.model.save(path)

    def _maybe_save_best_checkpoint(self, records: list[Any]) -> None:
        if not self.save_best_update:
            return

        if self.checkpoint_dir is None:
            return

        mean_rewards = [
            float(record.mean_reward)
            for record in records
            if isfinite(float(record.mean_reward))
        ]

        if not mean_rewards:
            return

        average_training_mean_reward = sum(mean_rewards) / len(mean_rewards)

        if average_training_mean_reward <= self.best_mean_reward:
            return

        self.best_mean_reward = average_training_mean_reward

        best_path = self.checkpoint_dir / f"{self.checkpoint_prefix}_best.zip"
        self.model.save(best_path)
