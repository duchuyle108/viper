from pathlib import Path
import random

import numpy as np
import torch

# Shared training paths for scenario s1.
OBSERVATION_JSON = Path("/Users/dhle/work/git_repos/viper/data/s1/observation/observation_distributions.json")
JOINT_OBSERVATION_JSON = Path("/Users/dhle/work/git_repos/viper/data/s1/observation/joint_observation_distributions.json")
LOG_DIR = Path("/Users/dhle/work/git_repos/viper/data/s1/training/logs")
MODEL_DIR = Path("/Users/dhle/work/git_repos/viper/data/s1/training/model")

# Shared attacker env names used in multi-env training.
ATTACKER_NAMES = [
    "opportunistic",
    "explorative",
    "stealthy_adaptive",
]

# Shared PPO config for fair comparison across training scripts.
TOTAL_TIMESTEPS = 4_500_000
PPO_LEARNING_RATE = 1e-4
PPO_N_STEPS = 3000
PPO_BATCH_SIZE = 200
PPO_N_EPOCHS = 10
PPO_GAMMA = 0.99
PPO_GAE_LAMBDA = 0.95
PPO_CLIP_RANGE = 0.2
PPO_ENT_COEF = 0.001
PPO_VF_COEF = 0.5
PPO_MAX_GRAD_NORM = 0.5
TRAINING_RANDOM_SEED = 108
PPO_POLICY_HIDDEN_SIZE = 256
PPO_VERBOSE = 0
PPO_TENSORBOARD_LOG = None

# Shared belief/LSTM policy settings used by training scripts.
LSTM_HIDDEN_SIZE = 32
LSTM_NUM_LAYERS = 1
LSTM_SHARED = False
LSTM_ENABLE_CRITIC_LSTM = True

STACKED_PPO_N_OBS = 4

# Shared training metrics/checkpoint settings.
CONFIDENCE_INTERVAL_PERCENTAGE = 95.0
METRICS_JSONL_NAME = ""  # empty string disables JSONL
PRINT_METRICS_TO_CLI = True
FSYNC_METRICS = False
SAVE_PERIODIC_EVERY_ROLLOUTS = 10
SAVE_BEST_UPDATE = False


def set_global_seed(seed: int | None) -> None:
    if seed is None:
        return
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
