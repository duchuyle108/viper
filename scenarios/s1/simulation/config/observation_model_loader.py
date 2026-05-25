import json
from pathlib import Path

from viper_core.estimation.observation_distributions import (
    DiscreteQuadraticKernelKDE,
    EmpiricalObservationDistribution,
)
from viper_core.simulation.factored_ot_intrusion_response.pomdp.observation_model import (
    FactoredObservationDistribution,
    FactoredOTObservationModel,
    ObservationKey,
)
from viper_core.simulation.factored_ot_intrusion_response.mdp.states import AttackerActionType


def _parse_action_type(action_type: str) -> AttackerActionType:
    for member in AttackerActionType:
        if member.value == action_type:
            return member

    raise ValueError(f"Unknown attacker action type: {action_type}")


def _parse_observation_key(raw_key: str) -> ObservationKey:
    action_type_str, target_host, target_process = raw_key.split("|")
    action_type = _parse_action_type(action_type_str)

    return ObservationKey(
        action_type=action_type,
        target_host=target_host or None,
        target_process=target_process or None,
    )


def _build_factored_distribution(
    hosts: tuple[str, ...],
    processes: tuple[str, ...],
    entry: dict,
) -> FactoredObservationDistribution:
    global_dist = entry["global_traffic"]
    host_dist = entry["host_traffic"]
    process_dist = entry["process_traffic"]

    return FactoredObservationDistribution(
        global_distribution=EmpiricalObservationDistribution(
            support=global_dist["support"],
            probabilities=global_dist["probs"],
        ),
        host_distributions={
            host: EmpiricalObservationDistribution(
                support=host_dist[host]["support"],
                probabilities=host_dist[host]["probs"],
            )
            for host in hosts
        },
        process_distributions={
            process: EmpiricalObservationDistribution(
                support=process_dist[process]["support"],
                probabilities=process_dist[process]["probs"],
            )
            for process in processes
        },
    )


def _build_factored_distribution_with_kde(
    hosts: tuple[str, ...],
    processes: tuple[str, ...],
    entry: dict,
    bandwidth: int,
) -> FactoredObservationDistribution:
    global_dist = entry["global_traffic"]
    host_dist = entry["host_traffic"]
    process_dist = entry["process_traffic"]

    return FactoredObservationDistribution(
        global_distribution=DiscreteQuadraticKernelKDE(
            support=global_dist["support"],
            probabilities=global_dist["probs"],
            bandwidth=bandwidth,
        ),
        host_distributions={
            host: DiscreteQuadraticKernelKDE(
                support=host_dist[host]["support"],
                probabilities=host_dist[host]["probs"],
                bandwidth=bandwidth,
            )
            for host in hosts
        },
        process_distributions={
            process: DiscreteQuadraticKernelKDE(
                support=process_dist[process]["support"],
                probabilities=process_dist[process]["probs"],
                bandwidth=bandwidth,
            )
            for process in processes
        },
    )


def load_factored_independent_observation_model(
    path: Path,
    hosts: tuple[str, ...],
    processes: tuple[str, ...],
) -> FactoredOTObservationModel:
    with path.open("r") as file:
        payload = json.load(file)

    raw_distributions = payload["distributions"]
    distributions: dict[ObservationKey, FactoredObservationDistribution] = {}

    for raw_key, entry in raw_distributions.items():
        key = _parse_observation_key(raw_key)
        distributions[key] = _build_factored_distribution(
            hosts=hosts,
            processes=processes,
            entry=entry,
        )

    idle_key = ObservationKey(action_type=AttackerActionType.IDLE)
    default_distribution = distributions[idle_key]

    return FactoredOTObservationModel.from_independent(
        distributions=distributions,
        default_distribution=default_distribution,
    )


def load_factored_independent_kde_observation_model(
    path: Path,
    hosts: tuple[str, ...],
    processes: tuple[str, ...],
    bandwidth: int = 1,
) -> FactoredOTObservationModel:
    with path.open("r") as file:
        payload = json.load(file)

    raw_distributions = payload["distributions"]
    distributions: dict[ObservationKey, FactoredObservationDistribution] = {}

    for raw_key, entry in raw_distributions.items():
        key = _parse_observation_key(raw_key)
        distributions[key] = _build_factored_distribution_with_kde(
            hosts=hosts,
            processes=processes,
            entry=entry,
            bandwidth=bandwidth,
        )

    idle_key = ObservationKey(action_type=AttackerActionType.IDLE)
    default_distribution = distributions[idle_key]

    return FactoredOTObservationModel.from_independent(
        distributions=distributions,
        default_distribution=default_distribution,
    )
