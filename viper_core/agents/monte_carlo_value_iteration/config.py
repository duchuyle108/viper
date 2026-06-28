from dataclasses import dataclass
from pathlib import Path


@dataclass
class MonteCarloValueIterationConfig:
    num_episodes: int
    gamma: float = 0.99
    epsilon_start: float = 0.2
    epsilon_end: float = 0.02
    observation_bin_width: float = 250.0
    default_action: int = 0
    seed: int | None = None
    model_checkpoint_dir: Path | None = None
