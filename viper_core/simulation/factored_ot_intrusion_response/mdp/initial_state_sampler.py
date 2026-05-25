from simulation.pomdp import InitialStateSampler

from .config import FactoredOTPOMDPConfig
from .states import (
    AttackerActionState,
    AttackerActionType,
    AttackerMemoryState,
    FactoredOTState,
    HostState,
    ProcessState,
)


class FactoredOTInitialStateSampler(InitialStateSampler):
    def __init__(
        self,
        config: FactoredOTPOMDPConfig,
        attacker_strategy: str,
    ):
        self.config = config
        self.attacker_strategy = attacker_strategy

    def sample(self) -> FactoredOTState:
        return FactoredOTState(
            host_states={
                host: HostState.UNDISCOVERED
                for host in self.config.hosts
            },
            process_states={
                process: ProcessState.WORKING
                for process in self.config.processes
            },
            attacker_action_state=AttackerActionState(
                action_type=AttackerActionType.IDLE,
                target_host= None,
                target_process=None,
                valid=True
            ),
            attacker_strategy=self.attacker_strategy,
            attacker_memory=AttackerMemoryState(
                steps=0,
                exploit_attempts={host: 0 for host in self.config.hosts},
                exploit_successes={host: 0 for host in self.config.hosts},
                host_interrupt_counts={host: 0 for host in self.config.hosts},
                process_interrupt_counts={process: 0 for process in self.config.processes},
                host_touch_counts={host: 0 for host in self.config.hosts},
                process_touch_counts={process: 0 for process in self.config.processes},
                last_action=None,
            ),
        )
