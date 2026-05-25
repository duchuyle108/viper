import random

from ..mdp.config import FactoredOTPOMDPConfig
from ..mdp.states import FactoredOTState, HostState, ProcessState
from .base import AttackerPolicy
from .common import (
    exploit_host_action,
    idle_action,
    inspect_host_action,
    scan_host_action,
    scan_network_action,
    tamper_process_action,
)


class RandomValidActionPolicy(AttackerPolicy):
    def __init__(self, config: FactoredOTPOMDPConfig):
        self.config = config

    def sample_action(self, state: FactoredOTState):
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
                    actions.append(
                        tamper_process_action(
                            host=host,
                            process=process,
                        )
                    )

        return random.choice(actions)
