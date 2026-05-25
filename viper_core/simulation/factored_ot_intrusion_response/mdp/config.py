from dataclasses import dataclass

from .states import HostState, ProcessState


@dataclass(frozen=True)
class FactoredOTRewardConfig:
    host_state_rewards: dict[HostState, float]
    process_state_rewards: dict[ProcessState, float]
    restart_host_rewards: dict[str, float]
    restart_process_rewards: dict[str, float]
    idle_reward: float = 0.0

@dataclass(frozen=True)
class FactoredOTPOMDPConfig:
    hosts: tuple[str, ...]
    processes: tuple[str, ...]
    host_process_map: dict[str, tuple[str, ...]]
    horizon: int
    reward_config: FactoredOTRewardConfig
    exploitation_success_probs: dict[str, float]
    discount_factor: float = 1.0