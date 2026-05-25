import numpy as np

from .base import BeliefAggregator


class FactoredOTBeliefAggregator(BeliefAggregator):
    def __init__(
        self,
        hosts: tuple[str, ...],
        processes: tuple[str, ...],
        host_state_order: tuple[object, ...],
        process_state_order: tuple[object, ...],
        strategy_order: tuple[str, ...],
        attacker_action_type_order: tuple[object, ...],
        attacker_target_host_order: tuple[object, ...],
        attacker_target_process_order: tuple[object, ...],
    ):
        self.hosts = hosts
        self.processes = processes
        self.host_state_order = host_state_order
        self.process_state_order = process_state_order
        self.strategy_order = strategy_order
        self.attacker_action_type_order = attacker_action_type_order
        self.attacker_target_host_order = attacker_target_host_order
        self.attacker_target_process_order = attacker_target_process_order

    def output_size(self) -> int:
        return (
            len(self.hosts) * len(self.host_state_order)
            + len(self.processes) * len(self.process_state_order)
            + len(self.strategy_order)
            + len(self.attacker_action_type_order)
            + len(self.attacker_target_host_order)
            + len(self.attacker_target_process_order)
        )

    def aggregate(
        self,
        states: list[object],
        weights: list[float],
    ) -> np.ndarray:
        values: list[float] = []

        for host in self.hosts:
            for host_state in self.host_state_order:
                probability = 0.0
                for state, weight in zip(states, weights, strict=True):
                    if state.host_states[host] == host_state:
                        probability += weight
                values.append(probability)

        for process in self.processes:
            for process_state in self.process_state_order:
                probability = 0.0
                for state, weight in zip(states, weights, strict=True):
                    if state.process_states[process] == process_state:
                        probability += weight
                values.append(probability)

        for strategy_name in self.strategy_order:
            probability = 0.0
            for state, weight in zip(states, weights, strict=True):
                if state.attacker_strategy == strategy_name:
                    probability += weight
            values.append(probability)

        for action_type in self.attacker_action_type_order:
            probability = 0.0
            for state, weight in zip(states, weights, strict=True):
                if state.attacker_action_state.action_type == action_type:
                    probability += weight
            values.append(probability)

        for target_host in self.attacker_target_host_order:
            probability = 0.0
            for state, weight in zip(states, weights, strict=True):
                if state.attacker_action_state.target_host == target_host:
                    probability += weight
            values.append(probability)

        for target_process in self.attacker_target_process_order:
            probability = 0.0
            for state, weight in zip(states, weights, strict=True):
                if state.attacker_action_state.target_process == target_process:
                    probability += weight
            values.append(probability)

        return np.asarray(values, dtype=np.float32)
