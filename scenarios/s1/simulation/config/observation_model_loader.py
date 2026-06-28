import json
import math
import random
from pathlib import Path

from viper_core.estimation.observation_distributions import (
    DiscreteQuadraticKernelKDE,
    EmpiricalObservationDistribution,
)
from viper_core.simulation.factored_ot_intrusion_response.pomdp.observation_model import (
    FactoredObservationDistribution,
    FactoredOTObservation,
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


class EmpiricalFactoredJointDistribution:
    def __init__(
        self,
        *,
        support: list[list[int]],
        probabilities: list[float],
        feature_order: list[str],
        nearest_neighbor_fallback: bool = False,
        nearest_neighbor_max_distance: float | None = None,
    ):
        if len(support) != len(probabilities):
            raise ValueError("support and probabilities must have the same length")
        if not support:
            raise ValueError("support must not be empty")

        total_prob = float(sum(probabilities))
        if total_prob <= 0.0:
            raise ValueError("probabilities must sum to a positive value")

        self._feature_order = tuple(feature_order)
        self._host_features = [
            name.removeprefix("host:")
            for name in self._feature_order
            if name.startswith("host:")
        ]
        self._process_features = [
            name.removeprefix("process:")
            for name in self._feature_order
            if name.startswith("process:")
        ]
        self._support_tuples = [tuple(int(value) for value in vector) for vector in support]
        self._probabilities = [float(probability) / total_prob for probability in probabilities]
        self._prob_by_vector = dict(zip(self._support_tuples, self._probabilities, strict=True))
        self._nearest_neighbor_fallback = nearest_neighbor_fallback
        self._nearest_neighbor_max_distance = nearest_neighbor_max_distance
        self._feature_scales = self._build_feature_scales()

    def _to_vector(self, observation: FactoredOTObservation) -> tuple[int, ...]:
        values = [int(observation.global_traffic)]
        values.extend(int(observation.host_traffic.get(host, 0)) for host in self._host_features)
        values.extend(
            int(observation.process_traffic.get(process, 0))
            for process in self._process_features
        )
        return tuple(values)

    def _to_observation(self, vector: tuple[int, ...]) -> FactoredOTObservation:
        global_traffic = int(vector[0])
        host_offset = 1
        process_offset = host_offset + len(self._host_features)

        host_traffic = {
            host: int(vector[host_offset + index])
            for index, host in enumerate(self._host_features)
        }
        process_traffic = {
            process: int(vector[process_offset + index])
            for index, process in enumerate(self._process_features)
        }
        return FactoredOTObservation(
            global_traffic=global_traffic,
            host_traffic=host_traffic,
            process_traffic=process_traffic,
        )

    def sample(self) -> FactoredOTObservation:
        sampled_vector = random.choices(
            self._support_tuples,
            weights=self._probabilities,
            k=1,
        )[0]
        return self._to_observation(sampled_vector)

    def prob(self, observation: FactoredOTObservation) -> float:
        vector = self._to_vector(observation=observation)
        probability = self._prob_by_vector.get(vector)
        if probability is not None:
            return probability
        if not self._nearest_neighbor_fallback:
            return 0.0

        nearest_vector, nearest_distance = self._nearest_supported_vector(vector=vector)
        if (
            self._nearest_neighbor_max_distance is not None
            and nearest_distance > self._nearest_neighbor_max_distance
        ):
            return 0.0
        return self._prob_by_vector[nearest_vector]

    def log_prob(self, observation: FactoredOTObservation) -> float:
        probability = self.prob(observation=observation)
        if probability <= 0.0:
            return -math.inf
        return math.log(probability)

    def _build_feature_scales(self) -> tuple[float, ...]:
        columns = list(zip(*self._support_tuples, strict=True))
        scales: list[float] = []
        for column in columns:
            min_value = min(column)
            max_value = max(column)
            scales.append(float(max(1, max_value - min_value)))
        return tuple(scales)

    def _normalised_l1_distance(
        self,
        *,
        left: tuple[int, ...],
        right: tuple[int, ...],
    ) -> float:
        return sum(
            abs(left_value - right_value) / scale
            for left_value, right_value, scale in zip(
                left,
                right,
                self._feature_scales,
                strict=True,
            )
        )

    def _nearest_supported_vector(
        self,
        *,
        vector: tuple[int, ...],
    ) -> tuple[tuple[int, ...], float]:
        nearest_vector = min(
            self._support_tuples,
            key=lambda support_vector: self._normalised_l1_distance(
                left=vector,
                right=support_vector,
            ),
        )
        nearest_distance = self._normalised_l1_distance(
            left=vector,
            right=nearest_vector,
        )
        return nearest_vector, nearest_distance


def load_factored_joint_observation_model(
    path: Path,
    hosts: tuple[str, ...],
    processes: tuple[str, ...],
    nearest_neighbor_fallback: bool = False,
    nearest_neighbor_max_distance: float | None = None,
) -> FactoredOTObservationModel:
    with path.open("r") as file:
        payload = json.load(file)

    metadata = payload.get("metadata", {})
    feature_order = metadata.get("feature_order")
    if not feature_order:
        feature_order = [
            "global_traffic",
            *[f"host:{host}" for host in hosts],
            *[f"process:{process}" for process in processes],
        ]

    raw_distributions = payload["distributions"]
    distributions: dict[ObservationKey, EmpiricalFactoredJointDistribution] = {}

    for raw_key, entry in raw_distributions.items():
        key = _parse_observation_key(raw_key)
        distributions[key] = EmpiricalFactoredJointDistribution(
            support=entry["support"],
            probabilities=entry["probs"],
            feature_order=feature_order,
            nearest_neighbor_fallback=nearest_neighbor_fallback,
            nearest_neighbor_max_distance=nearest_neighbor_max_distance,
        )

    idle_key = ObservationKey(action_type=AttackerActionType.IDLE)
    default_distribution = distributions[idle_key]

    return FactoredOTObservationModel.from_joint(
        distributions=distributions,
        default_distribution=default_distribution,
    )
