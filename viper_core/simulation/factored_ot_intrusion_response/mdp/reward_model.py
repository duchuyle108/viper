from simulation.pomdp import RewardModel

from .actions import DefenderAction
from .config import FactoredOTRewardConfig
from .states import FactoredOTState
from viper_core.simulation.factored_ot_intrusion_response.utils.utils import (
    is_idle_defender_action,
    is_restart_system_action,
)


class FactoredOTRewardModel(RewardModel):
    def __init__(self, config: FactoredOTRewardConfig):
        self.config = config

    def reward(
        self,
        state: FactoredOTState,
        action: DefenderAction,
        next_state: FactoredOTState,
    ) -> float:
        value = 0.0

        for host_state in next_state.host_states.values():
            value += self.config.host_state_rewards.get(host_state, 0.0)

        for process_state in next_state.process_states.values():
            value += self.config.process_state_rewards.get(process_state, 0.0)

        value += self._action_reward(action, state)

        return value

    def _action_reward(
        self,
        action: DefenderAction,
        state: FactoredOTState,
    ) -> float:
        if is_idle_defender_action(action):
            return self.config.idle_reward

        if is_restart_system_action(action):
            return (
                sum(
                    self.config.restart_host_rewards.get(host, 0.0)
                    for host in state.host_states
                )
                + sum(
                    self.config.restart_process_rewards.get(process, 0.0)
                    for process in state.process_states
                )
            )

        if action.target_host is not None:
            return self.config.restart_host_rewards.get(
                action.target_host,
                0.0,
            )

        if action.target_process is not None:
            return self.config.restart_process_rewards.get(
                action.target_process,
                0.0,
            )

        return 0.0
