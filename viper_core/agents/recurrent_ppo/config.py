from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass(frozen=True)
class RecurrentPPOConfig:
    total_timesteps: int = 200_000
    learning_rate: float = 3e-4

    n_steps: int = 2000
    batch_size: int = 100
    n_epochs: int = 10

    gamma: float = 0.99
    gae_lambda: float = 0.95

    clip_range: float = 0.2

    ent_coef: float = 0.0
    vf_coef: float = 0.5

    max_grad_norm: float = 0.5
    optimizer: Literal["adam", "adamw", "rmsprop", "sgd"] = "adam"
    optimizer_kwargs: dict[str, float] | None = None

    seed: int | None = None
    verbose: int = 1

    tensorboard_log: Path | None = None
    mlp_hidden_layers: list[int] | tuple[int, ...] | None = None
    confidence_interval_percentage: float = 95.0

    # Recurrent policy options
    lstm_hidden_size: int = 128
    n_lstm_layers: int = 1
    shared_lstm: bool = False
    enable_critic_lstm: bool = True

    # Model checkpointing
    model_checkpoint_dir: Path | None = None
    checkpoint_prefix: str = "ppo"
    save_periodic_every_rollouts: int | None = None
    save_best_update: bool = False

    # Metrics outputs
    metrics_csv_path: Path | None = None
    metrics_jsonl_path: Path | None = None
    print_metrics_to_cli: bool = True
    fsync_metrics: bool = False
