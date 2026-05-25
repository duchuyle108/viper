from dataclasses import dataclass
from enum import Enum


class HostState(str, Enum):
    UNDISCOVERED = "U"
    DISCOVERED = "D"
    SCANNED = "S"
    EXPLOITED = "E"
    INSPECTED = "I"


class ProcessState(str, Enum):
    WORKING = "W"
    CORRUPTED = "C"


class AttackerActionType(str, Enum):
    IDLE = "idle"
    SCAN_NETWORK = "scan_network"
    SCAN_HOST = "scan_host"
    EXPLOIT_HOST = "exploit_host"
    INSPECT_HOST = "inspect_host"
    TAMPER_PROCESS = "tamper_process"


@dataclass(frozen=True)
class AttackerActionState:
    action_type: AttackerActionType
    target_host: str | None = None
    target_process: str | None = None
    valid: bool = True


@dataclass
class AttackerMemoryState:
    steps: int
    exploit_attempts: dict[str, int]
    exploit_successes: dict[str, int]
    host_interrupt_counts: dict[str, int]
    process_interrupt_counts: dict[str, int]
    host_touch_counts: dict[str, int]
    process_touch_counts: dict[str, int]
    last_action: AttackerActionState | None = None


@dataclass
class FactoredOTState:
    host_states: dict[str, HostState]
    process_states: dict[str, ProcessState]
    attacker_action_state: AttackerActionState
    attacker_strategy: str | None = None
    attacker_memory: AttackerMemoryState | None = None
