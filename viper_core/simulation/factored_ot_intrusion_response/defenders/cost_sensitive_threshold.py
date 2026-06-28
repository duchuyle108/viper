from dataclasses import dataclass
from typing import Sequence

from viper_core.simulation.factored_ot_intrusion_response.mdp.actions import DefenderAction
from viper_core.simulation.factored_ot_intrusion_response.mdp.config import (
    FactoredOTPOMDPConfig,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.states import (
    AttackerActionType,
    HostState,
    ProcessState,
)


@dataclass(frozen=True)
class _BeliefLayout:
    host_block: int
    process_block: int
    strategy_block: int
    action_type_block: int
    target_host_block: int
    target_process_block: int


class CostSensitiveThresholdDefenderPolicy:
    """
    Rule-based defender using thresholded expected damage from belief state:
    1) restart highest-risk process if risk exceeds process restart cost
    2) else restart highest-risk host if risk exceeds host restart cost
    3) else idle
    """

    def __init__(
        self,
        config: FactoredOTPOMDPConfig,
        strategy_names: Sequence[str],
    ):
        self.config = config
        self.strategy_names = tuple(strategy_names)

        self.host_state_order = tuple(HostState)
        self.process_state_order = tuple(ProcessState)
        self.attacker_action_type_order = tuple(AttackerActionType)
        self.attacker_target_host_order = (None, "all", *tuple(config.hosts))
        self.attacker_target_process_order = (None, *tuple(config.processes))

        self._layout = _BeliefLayout(
            host_block=len(config.hosts) * len(self.host_state_order),
            process_block=len(config.processes) * len(self.process_state_order),
            strategy_block=len(self.strategy_names),
            action_type_block=len(self.attacker_action_type_order),
            target_host_block=len(self.attacker_target_host_order),
            target_process_block=len(self.attacker_target_process_order),
        )

        # Simple risk map directly based on reward penalties (absolute value).
        self._host_state_risk = {
            state: abs(float(config.reward_config.host_state_rewards.get(state, 0.0)))
            for state in self.host_state_order
        }
        self._process_state_risk = {
            state: abs(float(config.reward_config.process_state_rewards.get(state, 0.0)))
            for state in self.process_state_order
        }

    def action_from_belief(
        self,
        belief_vector: Sequence[float],
    ) -> DefenderAction:
        host_risk, process_risk = self._expected_damage_by_entity(belief_vector)

        # 1) process mitigation first
        process, process_value = max(process_risk.items(), key=lambda item: item[1])
        process_restart_cost = abs(
            float(self.config.reward_config.restart_process_rewards.get(process, 0.0))
        )
        if process_value > process_restart_cost:
            return DefenderAction(target_process=process)

        # 2) then host mitigation
        host, host_value = max(host_risk.items(), key=lambda item: item[1])
        host_restart_cost = abs(
            float(self.config.reward_config.restart_host_rewards.get(host, 0.0))
        )
        if host_value > host_restart_cost:
            return DefenderAction(target_host=host)

        # 3) else idle
        return DefenderAction()

    def _expected_damage_by_entity(
        self,
        belief_vector: Sequence[float],
    ) -> tuple[dict[str, float], dict[str, float]]:
        values = list(map(float, belief_vector))
        expected_size = (
            self._layout.host_block
            + self._layout.process_block
            + self._layout.strategy_block
            + self._layout.action_type_block
            + self._layout.target_host_block
            + self._layout.target_process_block
        )
        if len(values) < expected_size:
            raise ValueError(
                f"belief_vector too short: expected >= {expected_size}, got {len(values)}"
            )

        offset = 0
        host_risk: dict[str, float] = {}
        process_risk: dict[str, float] = {}

        for host in self.config.hosts:
            probs = values[offset:offset + len(self.host_state_order)]
            offset += len(self.host_state_order)
            host_risk[host] = sum(
                probability * self._host_state_risk[state]
                for probability, state in zip(probs, self.host_state_order, strict=True)
            )

        for process in self.config.processes:
            probs = values[offset:offset + len(self.process_state_order)]
            offset += len(self.process_state_order)
            process_risk[process] = sum(
                probability * self._process_state_risk[state]
                for probability, state in zip(probs, self.process_state_order, strict=True)
            )

        return host_risk, process_risk
