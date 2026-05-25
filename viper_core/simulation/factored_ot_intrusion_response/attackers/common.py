from ..mdp.states import (
    AttackerActionState,
    AttackerActionType,
    FactoredOTState,
    HostState,
    ProcessState,
)


def idle_action() -> AttackerActionState:
    return AttackerActionState(
        action_type=AttackerActionType.IDLE,
        target_host=None,
        target_process=None,
    )


def scan_network_action() -> AttackerActionState:
    return AttackerActionState(
        action_type=AttackerActionType.SCAN_NETWORK,
        target_host="all",
        target_process=None,
    )


def scan_host_action(host: str) -> AttackerActionState:
    return AttackerActionState(
        action_type=AttackerActionType.SCAN_HOST,
        target_host=host,
        target_process=None,
    )


def exploit_host_action(host: str) -> AttackerActionState:
    return AttackerActionState(
        action_type=AttackerActionType.EXPLOIT_HOST,
        target_host=host,
        target_process=None,
    )


def inspect_host_action(host: str) -> AttackerActionState:
    return AttackerActionState(
        action_type=AttackerActionType.INSPECT_HOST,
        target_host=host,
        target_process=None,
    )


def tamper_process_action(
    host: str,
    process: str,
) -> AttackerActionState:
    return AttackerActionState(
        action_type=AttackerActionType.TAMPER_PROCESS,
        target_host=host,
        target_process=process,
    )


def is_initial_state(state: FactoredOTState) -> bool:
    return (
        all(host_state == HostState.UNDISCOVERED for host_state in state.host_states.values())
        and all(process_state == ProcessState.WORKING for process_state in state.process_states.values())
    )


def tamper_candidates(
    state: FactoredOTState,
    host_process_map: dict[str, tuple[str, ...]],
) -> list[tuple[str, str]]:
    candidates: list[tuple[str, str]] = []

    for host, host_state in state.host_states.items():
        if host_state != HostState.INSPECTED:
            continue

        for process in host_process_map.get(host, ()):
            if state.process_states.get(process) == ProcessState.WORKING:
                candidates.append((host, process))

    return candidates
