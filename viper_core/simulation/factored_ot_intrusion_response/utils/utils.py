from tabulate import tabulate
from typing import TYPE_CHECKING, Any

from viper_core.simulation.factored_ot_intrusion_response.mdp.actions import DefenderAction
from viper_core.simulation.factored_ot_intrusion_response.mdp.states import (
    AttackerActionState,
    FactoredOTState,
)

if TYPE_CHECKING:
    from viper_core.simulation.factored_ot_intrusion_response.pomdp.observation_model import (
        FactoredOTObservation,
    )


def state_to_table(state: FactoredOTState) -> str:
    attacker_action = state.attacker_action_state

    rows = []

    for host, host_state in state.host_states.items():
        rows.append(["host", host, host_state.value])

    for process, process_state in state.process_states.items():
        rows.append(["process", process, process_state.value])

    rows.extend(
        [
            ["attacker", "strategy", state.attacker_strategy],
            ["attacker_action", "type", attacker_action.action_type.value],
            ["attacker_action", "target_host", attacker_action.target_host],
            ["attacker_action", "target_process", attacker_action.target_process],
            ["attacker_action", "valid", attacker_action.valid],
        ]
    )

    return tabulate(
        rows,
        headers=["Category", "Component", "Value"],
        tablefmt="github",
    )


def observation_to_table(observation: "FactoredOTObservation" | Any) -> str:
    rows = [["global", "global_traffic", observation.global_traffic]]

    for host, traffic in observation.host_traffic.items():
        rows.append(["host", host, traffic])

    for process, traffic in observation.process_traffic.items():
        rows.append(["process", process, traffic])

    return tabulate(
        rows,
        headers=["Category", "Component", "Value"],
        tablefmt="github",
    )


def is_idle_attacker_action(action: AttackerActionState) -> bool:
    return action.target_host is None and action.target_process is None


def is_network_scan_action(action: AttackerActionState) -> bool:
    return action.target_host == "all" and action.target_process is None


def is_idle_defender_action(action: DefenderAction) -> bool:
    return action.target_host is None and action.target_process is None


def is_restart_system_action(action: DefenderAction) -> bool:
    return action.target_host == "all" and action.target_process == "all"
