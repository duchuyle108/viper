import numpy as np
from gymnasium import spaces

from viper_core.simulation.common.pomdp_gym import ActionMapper, ObservationMapper
from viper_core.simulation.factored_ot_intrusion_response.mdp.actions import DefenderAction
from viper_core.simulation.factored_ot_intrusion_response.mdp.config import (
    FactoredOTPOMDPConfig,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.states import (
    AttackerActionType,
    FactoredOTState,
    HostState,
    ProcessState,
)


class FactoredOTActionMapper(ActionMapper):
    def __init__(self, config: FactoredOTPOMDPConfig):
        self.config = config
        self.actions = self._build_actions()

    def _build_actions(self) -> list[DefenderAction]:
        actions = [DefenderAction()]

        for host in self.config.hosts:
            actions.append(DefenderAction(target_host=host))

        for process in self.config.processes:
            actions.append(DefenderAction(target_process=process))

        actions.append(
            DefenderAction(
                target_host="all",
                target_process="all",
            )
        )
        return actions

    def action_space(self):
        return spaces.Discrete(len(self.actions))

    def from_gym(self, gym_action) -> DefenderAction:
        index = int(gym_action)
        if index < 0 or index >= len(self.actions):
            raise ValueError(f"Invalid gym action index: {gym_action}")
        return self.actions[index]

    def to_gym(self, action: DefenderAction) -> int:
        return self.actions.index(action)


class FactoredOTMDPObservationMapper(ObservationMapper):
    def __init__(
        self,
        config: FactoredOTPOMDPConfig,
        strategy_order: tuple[str, ...],
    ):
        self.config = config
        self.host_state_order = tuple(HostState)
        self.process_state_order = tuple(ProcessState)
        self.action_type_order = tuple(AttackerActionType)
        self.strategy_order = tuple(strategy_order)
        self.attacker_target_host_order = (None, "all", *tuple(config.hosts))
        self.attacker_target_process_order = (None, *tuple(config.processes))

    def observation_space(self):
        size = (
            len(self.config.hosts) * len(self.host_state_order)
            + len(self.config.processes) * len(self.process_state_order)
            + len(self.action_type_order)
            + len(self.attacker_target_host_order)
            + len(self.attacker_target_process_order)
            + len(self.strategy_order)
        )
        return spaces.Box(
            low=0.0,
            high=1.0,
            shape=(size,),
            dtype=np.float32,
        )

    def to_gym(self, observation: FactoredOTState) -> np.ndarray:
        values: list[float] = []

        for host in self.config.hosts:
            state = observation.host_states[host]
            values.extend(1.0 if state == candidate else 0.0 for candidate in self.host_state_order)

        for process in self.config.processes:
            state = observation.process_states[process]
            values.extend(
                1.0 if state == candidate else 0.0
                for candidate in self.process_state_order
            )

        attacker_action = observation.attacker_action_state
        values.extend(
            1.0 if attacker_action.action_type == candidate else 0.0
            for candidate in self.action_type_order
        )
        values.extend(
            1.0 if attacker_action.target_host == candidate else 0.0
            for candidate in self.attacker_target_host_order
        )
        values.extend(
            1.0 if attacker_action.target_process == candidate else 0.0
            for candidate in self.attacker_target_process_order
        )

        strategy = observation.attacker_strategy
        values.extend(1.0 if strategy == candidate else 0.0 for candidate in self.strategy_order)
        return np.asarray(values, dtype=np.float32)

    def from_gym(self, gym_observation) -> FactoredOTState:
        raise NotImplementedError("This mapper is intended for state-to-vector encoding only.")
