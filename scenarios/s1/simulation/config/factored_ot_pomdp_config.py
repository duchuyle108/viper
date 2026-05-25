from viper_core.simulation.factored_ot_intrusion_response.mdp.config import (
    FactoredOTPOMDPConfig,
    FactoredOTRewardConfig,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.states import HostState, ProcessState

# Shared FactoredOTPOMDPEnv config for scenario s1.
HOSTS = ("hmi-0", "hmi-1", "ews-0")
PROCESSES = ("process-0", "process-1")
HOST_PROCESS_MAP = {
    "hmi-0": ("process-0", "process-1"),
    "hmi-1": ("process-0", "process-1"),
    "ews-0": ("process-0", "process-1"),
}
HORIZON = 100
EXPLOITATION_SUCCESS_PROBS = {
    "hmi-0": 0.75,
    "hmi-1": 0.75,
    "ews-0": 0.6,
}
DISCOUNT_FACTOR = 1.0

HOST_STATE_REWARDS = {
    HostState.UNDISCOVERED: 0.0,
    HostState.DISCOVERED: -0.1,
    HostState.SCANNED: -0.2,
    HostState.EXPLOITED: -1.0,
    HostState.INSPECTED: -2.0,
}
PROCESS_STATE_REWARDS = {
    ProcessState.WORKING: 0.0,
    ProcessState.CORRUPTED: -5.0,
}
RESTART_HOST_REWARDS = {
    "hmi-0": -1.5,
    "hmi-1": -1.5,
    "ews-0": -2.5,
}

RESTART_PROCESS_REWARDS = {
    "process-0": -3.0,
    "process-1": -3.0,
}


def make_factored_ot_pomdp_config() -> FactoredOTPOMDPConfig:
    reward_config = FactoredOTRewardConfig(
        host_state_rewards=HOST_STATE_REWARDS,
        process_state_rewards=PROCESS_STATE_REWARDS,
        restart_host_rewards=RESTART_HOST_REWARDS,
        restart_process_rewards=RESTART_PROCESS_REWARDS,
    )

    return FactoredOTPOMDPConfig(
        hosts=HOSTS,
        processes=PROCESSES,
        host_process_map=HOST_PROCESS_MAP,
        horizon=HORIZON,
        reward_config=reward_config,
        exploitation_success_probs=EXPLOITATION_SUCCESS_PROBS,
        discount_factor=DISCOUNT_FACTOR,
    )
