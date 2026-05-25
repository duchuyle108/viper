import random

from simulation.pomdp import TransitionModel

from .actions import DefenderAction
from ..attackers.base import AttackerPolicy
from .config import FactoredOTPOMDPConfig
from .states import (
    AttackerActionState,
    AttackerActionType,
    AttackerMemoryState,
    FactoredOTState,
    HostState,
    ProcessState,
)


class FactoredOTTransitionModel(TransitionModel):
    def __init__(
        self,
        config: FactoredOTPOMDPConfig,
        strategy_policies: dict[str, AttackerPolicy],
        random_seed: int | None = None,
    ):
        if not strategy_policies:
            raise ValueError("strategy_policies must not be empty")

        self.config = config
        self.strategy_policies = dict(strategy_policies)
        self._rng = random.Random(random_seed)
        self._strategy_names = tuple(self.strategy_policies.keys())

    def sample(
        self,
        state: FactoredOTState,
        action: DefenderAction,
    ) -> FactoredOTState:
        strategy_name = state.attacker_strategy
        if strategy_name is None:
            strategy_name = self._rng.choice(self._strategy_names)

        attacker_policy = self.strategy_policies.get(strategy_name)
        if attacker_policy is None:
            raise ValueError(f"Unknown attacker strategy in state: {strategy_name}")

        attacker_action = attacker_policy.sample_action(state)

        return self.sample_with_attacker_action(
            state=state,
            action=action,
            attacker_action=attacker_action,
            next_strategy=strategy_name,
        )

    def sample_with_attacker_action(
        self,
        state: FactoredOTState,
        action: DefenderAction,
        attacker_action: AttackerActionState,
        next_strategy: str | None = None,
    ) -> FactoredOTState:
        host_states = dict(state.host_states)
        process_states = dict(state.process_states)

        self._apply_defender_action(
            host_states=host_states,
            process_states=process_states,
            action=action,
        )

        attacker_action = self._apply_attacker_action(
            host_states=host_states,
            process_states=process_states,
            action=attacker_action,
        )

        next_memory = self._next_attacker_memory(
            state=state,
            next_host_states=host_states,
            next_process_states=process_states,
            applied_attacker_action=attacker_action,
        )

        return FactoredOTState(
            host_states=host_states,
            process_states=process_states,
            attacker_action_state=attacker_action,
            attacker_strategy=(
                next_strategy
                if next_strategy is not None
                else state.attacker_strategy
            ),
            attacker_memory=next_memory,
        )

    def valid_attacker_actions(
        self,
        state: FactoredOTState,
    ) -> list[AttackerActionState]:
        return [
            candidate
            for candidate in self._enumerate_candidate_attacker_actions()
            if self._is_attacker_action_valid(
                host_states=state.host_states,
                process_states=state.process_states,
                action=candidate,
            )
        ]

    def probability(
        self,
        state: FactoredOTState,
        action: DefenderAction,
        next_state: FactoredOTState,
    ) -> float:
        raise NotImplementedError

    def _enumerate_candidate_attacker_actions(self) -> list[AttackerActionState]:
        actions: list[AttackerActionState] = [
            AttackerActionState(action_type=AttackerActionType.IDLE),
            AttackerActionState(
                action_type=AttackerActionType.SCAN_NETWORK,
                target_host="all",
            ),
        ]

        for host in self.config.hosts:
            actions.append(
                AttackerActionState(
                    action_type=AttackerActionType.SCAN_HOST,
                    target_host=host,
                )
            )
            actions.append(
                AttackerActionState(
                    action_type=AttackerActionType.EXPLOIT_HOST,
                    target_host=host,
                )
            )
            actions.append(
                AttackerActionState(
                    action_type=AttackerActionType.INSPECT_HOST,
                    target_host=host,
                )
            )
            for process in self.config.host_process_map.get(host, ()):
                actions.append(
                    AttackerActionState(
                        action_type=AttackerActionType.TAMPER_PROCESS,
                        target_host=host,
                        target_process=process,
                    )
                )

        return actions

    def _apply_defender_action(
        self,
        host_states: dict[str, HostState],
        process_states: dict[str, ProcessState],
        action: DefenderAction,
    ) -> None:
        if action.target_host == "all":
            for host in host_states:
                host_states[host] = HostState.UNDISCOVERED

        elif action.target_host is not None:
            if action.target_host in host_states:
                host_states[action.target_host] = HostState.UNDISCOVERED

        if action.target_process == "all":
            for process in process_states:
                process_states[process] = ProcessState.WORKING

        elif action.target_process is not None:
            if action.target_process in process_states:
                process_states[action.target_process] = ProcessState.WORKING

    def _apply_attacker_action(
        self,
        host_states: dict[str, HostState],
        process_states: dict[str, ProcessState],
        action: AttackerActionState,
    ) -> AttackerActionState:
        valid = self._is_attacker_action_valid(
            host_states=host_states,
            process_states=process_states,
            action=action,
        )

        action = AttackerActionState(
            action_type=action.action_type,
            target_host=action.target_host,
            target_process=action.target_process,
            valid=valid,
        )

        if not valid:
            return action

        if action.action_type == AttackerActionType.IDLE:
            return action

        if action.action_type == AttackerActionType.SCAN_NETWORK:
            for host, host_state in host_states.items():
                if host_state == HostState.UNDISCOVERED:
                    host_states[host] = HostState.DISCOVERED
            return action

        if action.action_type == AttackerActionType.SCAN_HOST:
            if action.target_host is not None:
                self._apply_scan_host(
                    host=action.target_host,
                    host_states=host_states,
                )
            return action

        if action.action_type == AttackerActionType.EXPLOIT_HOST:
            if action.target_host is not None:
                self._apply_exploit_host(
                    host=action.target_host,
                    host_states=host_states,
                )
            return action

        if action.action_type == AttackerActionType.INSPECT_HOST:
            if action.target_host is not None:
                self._apply_inspect_host(
                    host=action.target_host,
                    host_states=host_states,
                )
            return action

        if action.action_type == AttackerActionType.TAMPER_PROCESS:
            self._apply_tamper_process(
                process_states=process_states,
                target_process=action.target_process,
            )
            return action

        return action

    def _is_attacker_action_valid(
        self,
        host_states: dict[str, HostState],
        process_states: dict[str, ProcessState],
        action: AttackerActionState,
    ) -> bool:
        if action.action_type == AttackerActionType.IDLE:
            return (
                action.target_host is None
                and action.target_process is None
            )

        if action.action_type == AttackerActionType.SCAN_NETWORK:
            return (
                action.target_host == "all"
                and action.target_process is None
            )

        host = action.target_host
        process = action.target_process

        if host is None or host not in host_states:
            return False

        host_state = host_states[host]

        if action.action_type == AttackerActionType.SCAN_HOST:
            return (
                process is None
                and host_state in {
                    HostState.DISCOVERED,
                    HostState.SCANNED,
                    HostState.EXPLOITED,
                    HostState.INSPECTED,
                }
            )

        if action.action_type == AttackerActionType.EXPLOIT_HOST:
            return (
                process is None
                and host_state in {
                    HostState.SCANNED,
                    HostState.EXPLOITED,
                    HostState.INSPECTED,
                }
            )

        if action.action_type == AttackerActionType.INSPECT_HOST:
            return (
                process is None
                and host_state in {
                    HostState.EXPLOITED,
                    HostState.INSPECTED,
                }
            )

        if action.action_type == AttackerActionType.TAMPER_PROCESS:
            return self._is_tamper_action_valid(
                host=host,
                process=process,
                host_states=host_states,
                process_states=process_states,
            )

        return False

    def _is_tamper_action_valid(
        self,
        host: str,
        process: str | None,
        host_states: dict[str, HostState],
        process_states: dict[str, ProcessState],
    ) -> bool:
        if process is None:
            return False

        if process not in process_states:
            return False

        if process not in self.config.host_process_map.get(host, ()):
            return False

        return host_states[host] == HostState.INSPECTED

    def _apply_scan_host(
        self,
        host: str,
        host_states: dict[str, HostState],
    ) -> None:
        if host_states[host] == HostState.DISCOVERED:
            host_states[host] = HostState.SCANNED

    def _apply_exploit_host(
        self,
        host: str,
        host_states: dict[str, HostState],
    ) -> None:
        if host_states[host] != HostState.SCANNED:
            return

        success_probability = self.config.exploitation_success_probs.get(
            host,
            1.0,
        )

        if random.random() < success_probability:
            host_states[host] = HostState.EXPLOITED

    def _apply_inspect_host(
        self,
        host: str,
        host_states: dict[str, HostState],
    ) -> None:
        if host_states[host] == HostState.EXPLOITED:
            host_states[host] = HostState.INSPECTED

    def _apply_tamper_process(
        self,
        process_states: dict[str, ProcessState],
        target_process: str | None,
    ) -> None:
        if target_process is None:
            return

        process_states[target_process] = ProcessState.CORRUPTED

    def _next_attacker_memory(
        self,
        state: FactoredOTState,
        next_host_states: dict[str, HostState],
        next_process_states: dict[str, ProcessState],
        applied_attacker_action: AttackerActionState,
    ) -> AttackerMemoryState:
        current = state.attacker_memory
        if current is None:
            current = AttackerMemoryState(
                steps=0,
                exploit_attempts={host: 0 for host in self.config.hosts},
                exploit_successes={host: 0 for host in self.config.hosts},
                host_interrupt_counts={host: 0 for host in self.config.hosts},
                process_interrupt_counts={process: 0 for process in self.config.processes},
                host_touch_counts={host: 0 for host in self.config.hosts},
                process_touch_counts={process: 0 for process in self.config.processes},
                last_action=None,
            )

        exploit_attempts = dict(current.exploit_attempts)
        exploit_successes = dict(current.exploit_successes)
        host_interrupt_counts = dict(current.host_interrupt_counts)
        process_interrupt_counts = dict(current.process_interrupt_counts)
        host_touch_counts = dict(current.host_touch_counts)
        process_touch_counts = dict(current.process_touch_counts)

        for host in self.config.hosts:
            prev_rank = self._host_rank(state.host_states[host])
            curr_rank = self._host_rank(next_host_states[host])
            if curr_rank < prev_rank:
                host_interrupt_counts[host] += 1

        for process in self.config.processes:
            prev_value = state.process_states[process]
            curr_value = next_process_states[process]
            if prev_value == ProcessState.CORRUPTED and curr_value == ProcessState.WORKING:
                process_interrupt_counts[process] += 1

        if (
            applied_attacker_action.action_type == AttackerActionType.EXPLOIT_HOST
            and applied_attacker_action.target_host is not None
            and applied_attacker_action.target_host in exploit_attempts
        ):
            host = applied_attacker_action.target_host
            exploit_attempts[host] += 1
            prev_rank = self._host_rank(state.host_states[host])
            curr_rank = self._host_rank(next_host_states[host])
            if curr_rank > prev_rank:
                exploit_successes[host] += 1

        target_host = applied_attacker_action.target_host
        if target_host in host_touch_counts:
            host_touch_counts[target_host] += 1

        target_process = applied_attacker_action.target_process
        if target_process in process_touch_counts:
            process_touch_counts[target_process] += 1

        return AttackerMemoryState(
            steps=current.steps + 1,
            exploit_attempts=exploit_attempts,
            exploit_successes=exploit_successes,
            host_interrupt_counts=host_interrupt_counts,
            process_interrupt_counts=process_interrupt_counts,
            host_touch_counts=host_touch_counts,
            process_touch_counts=process_touch_counts,
            last_action=applied_attacker_action,
        )

    @staticmethod
    def _host_rank(value: HostState) -> int:
        if value == HostState.UNDISCOVERED:
            return 0
        if value == HostState.DISCOVERED:
            return 1
        if value == HostState.SCANNED:
            return 2
        if value == HostState.EXPLOITED:
            return 3
        return 4
