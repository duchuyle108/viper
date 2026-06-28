import math
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..mdp.config import FactoredOTPOMDPConfig
from ..mdp.states import AttackerActionState, AttackerMemoryState, FactoredOTState, HostState, ProcessState
from .common import (
    exploit_host_action,
    idle_action,
    inspect_host_action,
    scan_host_action,
    scan_network_action,
    tamper_process_action,
)


class AttackerPolicy(ABC):
    @abstractmethod
    def sample_action(self, state: FactoredOTState) -> AttackerActionState:
        pass


HOST_RANK = {
    HostState.UNDISCOVERED: 0,
    HostState.DISCOVERED: 1,
    HostState.SCANNED: 2,
    HostState.EXPLOITED: 3,
    HostState.INSPECTED: 4,
}


@dataclass(frozen=True)
class ActionFeatures:
    action: AttackerActionState
    host: str | None
    process: str | None
    host_rank: int
    host_value: float
    process_value: float
    exploit_success: float
    host_interrupt: float
    process_interrupt: float
    host_uncertainty: float
    process_uncertainty: float


class AdaptiveBasePolicy(AttackerPolicy):
    def __init__(
        self,
        config: FactoredOTPOMDPConfig,
        host_values: dict[str, float] | None = None,
        process_values: dict[str, float] | None = None,
        base_idle_probability: float = 0.25,
        min_idle_probability: float = 0.03,
        max_idle_probability: float = 0.80,
        idle_progress_slope: float = 0.30,
        idle_interrupt_slope: float = 0.40,
    ):
        self.config = config
        self.host_values = host_values or self._default_host_values(config)
        self.process_values = process_values or self._default_process_values(config)

        self.base_idle_probability = base_idle_probability
        self.min_idle_probability = min_idle_probability
        self.max_idle_probability = max_idle_probability
        self.idle_progress_slope = idle_progress_slope
        self.idle_interrupt_slope = idle_interrupt_slope

    @staticmethod
    def _default_host_values(config: FactoredOTPOMDPConfig) -> dict[str, float]:
        values: dict[str, float] = {}
        for host in config.hosts:
            values[host] = abs(config.reward_config.restart_host_rewards.get(host, -1.0))
        return values

    @staticmethod
    def _default_process_values(config: FactoredOTPOMDPConfig) -> dict[str, float]:
        corruption_penalty = abs(
            config.reward_config.process_state_rewards.get(ProcessState.CORRUPTED, -1.0)
        )
        values: dict[str, float] = {}
        for process in config.processes:
            restart_penalty = abs(
                config.reward_config.restart_process_rewards.get(process, -1.0)
            )
            values[process] = corruption_penalty + restart_penalty
        return values

    def _memory(self, state: FactoredOTState) -> AttackerMemoryState | None:
        return state.attacker_memory

    def _host_interrupt_rate(self, host: str, state: FactoredOTState) -> float:
        memory = self._memory(state)
        if memory is None:
            return 0.0
        return memory.host_interrupt_counts[host] / max(1, memory.steps)

    def _process_interrupt_rate(self, process: str, state: FactoredOTState) -> float:
        memory = self._memory(state)
        if memory is None:
            return 0.0
        return memory.process_interrupt_counts[process] / max(1, memory.steps)

    def _exploit_success_rate(self, host: str, state: FactoredOTState) -> float:
        memory = self._memory(state)
        if memory is None:
            return self.config.exploitation_success_probs.get(host, 0.5)
        attempts = memory.exploit_attempts[host]
        if attempts == 0:
            return self.config.exploitation_success_probs.get(host, 0.5)
        return memory.exploit_successes[host] / attempts

    def _state_progress(self, state: FactoredOTState) -> float:
        host_progress = (
            sum(HOST_RANK[value] for value in state.host_states.values())
            / max(1, 4 * len(state.host_states))
        )
        process_progress = (
            sum(
                1
                for value in state.process_states.values()
                if value == ProcessState.CORRUPTED
            )
            / max(1, len(state.process_states))
        )
        return (0.7 * host_progress) + (0.3 * process_progress)

    def _global_interrupt_rate(self, state: FactoredOTState) -> float:
        memory = self._memory(state)
        if memory is None:
            return 0.0
        return (
            sum(memory.host_interrupt_counts.values())
            + sum(memory.process_interrupt_counts.values())
        ) / max(1, memory.steps)

    def _idle_probability(self, state: FactoredOTState) -> float:
        progress = self._state_progress(state)
        interruption_rate = self._global_interrupt_rate(state)
        value = (
            self.base_idle_probability
            - (self.idle_progress_slope * progress)
            + (self.idle_interrupt_slope * interruption_rate)
        )
        return min(
            self.max_idle_probability,
            max(self.min_idle_probability, value),
        )

    def _valid_actions(self, state: FactoredOTState) -> list[AttackerActionState]:
        actions = [
            idle_action(),
            scan_network_action(),
        ]

        for host, host_state in state.host_states.items():
            if host_state in {
                HostState.DISCOVERED,
                HostState.SCANNED,
                HostState.EXPLOITED,
                HostState.INSPECTED,
            }:
                actions.append(scan_host_action(host))

            if host_state in {
                HostState.SCANNED,
                HostState.EXPLOITED,
                HostState.INSPECTED,
            }:
                actions.append(exploit_host_action(host))

            if host_state in {
                HostState.EXPLOITED,
                HostState.INSPECTED,
            }:
                actions.append(inspect_host_action(host))

            if host_state != HostState.INSPECTED:
                continue

            for process in self.config.host_process_map.get(host, ()):
                if state.process_states.get(process) == ProcessState.WORKING:
                    actions.append(tamper_process_action(host, process))

        return actions

    def _features(
        self,
        action: AttackerActionState,
        state: FactoredOTState,
    ) -> ActionFeatures:
        host = action.target_host if action.target_host in state.host_states else None
        process = (
            action.target_process
            if action.target_process in state.process_states
            else None
        )
        host_rank = HOST_RANK[state.host_states[host]] if host is not None else 0
        host_value = self.host_values.get(host, 0.0) if host is not None else 0.0
        process_value = (
            self.process_values.get(process, 0.0) if process is not None else 0.0
        )
        exploit_success = self._exploit_success_rate(host, state) if host is not None else 0.0
        host_interrupt = self._host_interrupt_rate(host, state) if host is not None else 0.0
        process_interrupt = (
            self._process_interrupt_rate(process, state) if process is not None else 0.0
        )
        memory = self._memory(state)
        host_touch_count = memory.host_touch_counts.get(host, 0) if (memory is not None and host is not None) else 0
        host_uncertainty = 1.0 / math.sqrt(1.0 + host_touch_count)
        process_uncertainty = (
            1.0 / math.sqrt(
                1.0
                + (
                    memory.process_touch_counts.get(process, 0)
                    if (memory is not None and process is not None)
                    else 0
                )
            )
            if process is not None
            else 0.0
        )

        return ActionFeatures(
            action=action,
            host=host,
            process=process,
            host_rank=host_rank,
            host_value=host_value,
            process_value=process_value,
            exploit_success=exploit_success,
            host_interrupt=host_interrupt,
            process_interrupt=process_interrupt,
            host_uncertainty=host_uncertainty,
            process_uncertainty=process_uncertainty,
        )

    def _redundancy_factor(
        self,
        action: AttackerActionState,
        state: FactoredOTState,
    ) -> float:
        if action.target_host not in state.host_states:
            return 1.0

        host_state = state.host_states[action.target_host]
        action_type = action.action_type.value

        if action_type == "scan_host" and host_state in {
            HostState.SCANNED,
            HostState.EXPLOITED,
            HostState.INSPECTED,
        }:
            return 0.25

        if action_type == "exploit_host" and host_state in {
            HostState.EXPLOITED,
            HostState.INSPECTED,
        }:
            return 0.30

        if action_type == "inspect_host" and host_state == HostState.INSPECTED:
            return 0.45

        return 1.0

    def choose_action(self, state: FactoredOTState, score_fn) -> AttackerActionState:
        actions = self._valid_actions(state)
        idle = actions[0]
        non_idle = actions[1:]

        if random.random() < self._idle_probability(state):
            chosen = idle
        else:
            weighted_actions: list[AttackerActionState] = []
            weights: list[float] = []
            for action in non_idle:
                features = self._features(action, state)
                weight = max(0.01, score_fn(features, state))
                weight *= self._redundancy_factor(action, state)
                weighted_actions.append(action)
                weights.append(weight)
            chosen = random.choices(weighted_actions, weights=weights, k=1)[0]
        return chosen
