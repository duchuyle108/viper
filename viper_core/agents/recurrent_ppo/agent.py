from typing import Any

from sb3_contrib import RecurrentPPO
from stable_baselines3.common.vec_env import DummyVecEnv
from torch import optim

from viper_core.agents.common.interfaces import Agent
from viper_core.agents.common.monitor import TrainingMonitor
from viper_core.agents.common.writers import (
    CSVMetricWriter,
    ConsoleMetricWriter,
    JSONLMetricWriter,
    MultiMetricWriter,
)
from viper_core.agents.ppo.agent import _TrainingMonitorCallback
from viper_core.agents.recurrent_ppo.config import RecurrentPPOConfig
from viper_core.agents.recurrent_ppo.policy import RecurrentPPOPolicy


class RecurrentPPOAgent(Agent):
    def __init__(
        self,
        config: RecurrentPPOConfig,
        monitor: TrainingMonitor | None = None,
        policy_type: str = "MlpLstmPolicy",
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
    ) -> RecurrentPPOPolicy:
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

        model = RecurrentPPO(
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

        return RecurrentPPOPolicy(model)

    def _build_policy_kwargs(self) -> dict[str, Any]:
        policy_kwargs: dict[str, Any] = {
            "lstm_hidden_size": self.config.lstm_hidden_size,
            "n_lstm_layers": self.config.n_lstm_layers,
            "shared_lstm": self.config.shared_lstm,
            "enable_critic_lstm": self.config.enable_critic_lstm,
            "optimizer_class": self._resolve_optimizer_class(),
        }

        if self.config.mlp_hidden_layers is not None:
            net_arch = list(self.config.mlp_hidden_layers)
            if not net_arch:
                raise ValueError("mlp_hidden_layers cannot be empty.")
            if any((not isinstance(width, int)) or width <= 0 for width in net_arch):
                raise ValueError("mlp_hidden_layers must contain positive integers only.")
            policy_kwargs["net_arch"] = net_arch

        if self.config.optimizer_kwargs is not None:
            policy_kwargs["optimizer_kwargs"] = dict(self.config.optimizer_kwargs)

        return policy_kwargs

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
