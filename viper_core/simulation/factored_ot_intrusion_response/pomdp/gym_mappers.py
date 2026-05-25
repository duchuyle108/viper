import numpy as np
from gymnasium import spaces

from viper_core.simulation.common.pomdp_gym import ActionMapper, ObservationMapper

from ..mdp.actions import DefenderAction
from ..mdp.config import FactoredOTPOMDPConfig
from .observation_model import FactoredOTObservation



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


class FactoredOTObservationMapper(ObservationMapper):
    def __init__(
        self,
        config: FactoredOTPOMDPConfig,
        max_traffic_value: float,
    ):
        self.config = config
        self.max_traffic_value = max_traffic_value

    def observation_space(self):
        size = 1 + len(self.config.hosts) + len(self.config.processes)

        return spaces.Box(
            low=0.0,
            high=self.max_traffic_value,
            shape=(size,),
            dtype=np.float32,
        )

    def to_gym(self, observation: FactoredOTObservation) -> np.ndarray:
        values = [observation.global_traffic]

        values.extend(
            observation.host_traffic.get(host, 0)
            for host in self.config.hosts
        )

        values.extend(
            observation.process_traffic.get(process, 0)
            for process in self.config.processes
        )

        return np.asarray(values, dtype=np.float32)

    def from_gym(
            self,
            gym_observation,
    ) -> FactoredOTObservation:
        values = list(gym_observation)
        expected_size = 1 + len(self.config.hosts) + len(self.config.processes)
        if len(values) != expected_size:
            raise ValueError(
                "Invalid gym observation size: "
                f"expected {expected_size}, got {len(values)}"
            )

        global_traffic = int(values[0])

        host_traffic = {}
        process_traffic = {}

        offset = 1

        for host in self.config.hosts:
            host_traffic[host] = int(values[offset])
            offset += 1

        for process in self.config.processes:
            process_traffic[process] = int(values[offset])
            offset += 1

        return FactoredOTObservation(
            global_traffic=global_traffic,
            host_traffic=host_traffic,
            process_traffic=process_traffic,
        )
