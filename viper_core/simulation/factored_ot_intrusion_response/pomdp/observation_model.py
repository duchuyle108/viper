from dataclasses import dataclass
from typing import Protocol

from viper_core.estimation.observation_models import (
    IndependentComponentObservationModel,
    JointObservationModel,
)
from viper_core.estimation.observation_distributions import ObservationDistribution
from simulation.pomdp.observation import ObservationModel

from ..mdp.actions import DefenderAction
from ..mdp.states import AttackerActionState, AttackerActionType, FactoredOTState


@dataclass(frozen=True)
class FactoredOTObservation:
    global_traffic: int
    host_traffic: dict[str, int]
    process_traffic: dict[str, int]


@dataclass(frozen=True)
class ObservationKey:
    action_type: AttackerActionType
    target_host: str | None = None
    target_process: str | None = None


class FactoredObservationSampler(Protocol):
    def sample(self) -> FactoredOTObservation:
        ...


class FactoredObservationBackend(Protocol):
    def sample(self, key: ObservationKey) -> FactoredOTObservation:
        ...

    def prob(self, observation: FactoredOTObservation, key: ObservationKey) -> float:
        ...

    def log_prob(self, observation: FactoredOTObservation, key: ObservationKey) -> float:
        ...


@dataclass
class FactoredObservationDistribution:
    global_distribution: ObservationDistribution
    host_distributions: dict[str, ObservationDistribution]
    process_distributions: dict[str, ObservationDistribution]

    def sample(self) -> FactoredOTObservation:
        return FactoredOTObservation(
            global_traffic=self.global_distribution.sample(),
            host_traffic={
                host: distribution.sample()
                for host, distribution in self.host_distributions.items()
            },
            process_traffic={
                process: distribution.sample()
                for process, distribution in self.process_distributions.items()
            },
        )


def _flatten_observation(
    observation: FactoredOTObservation,
) -> dict[str, int]:
    flattened = {"global_traffic": observation.global_traffic}

    flattened.update({
        f"host:{host}": value
        for host, value in observation.host_traffic.items()
    })
    flattened.update({
        f"process:{process}": value
        for process, value in observation.process_traffic.items()
    })

    return flattened


def _unflatten_observation(
    flattened: dict[str, int],
) -> FactoredOTObservation:
    return FactoredOTObservation(
        global_traffic=flattened["global_traffic"],
        host_traffic={
            key.removeprefix("host:"): value
            for key, value in flattened.items()
            if key.startswith("host:")
        },
        process_traffic={
            key.removeprefix("process:"): value
            for key, value in flattened.items()
            if key.startswith("process:")
        },
    )


class _IndependentFactoredBackend:
    def __init__(
        self,
        distributions: dict[ObservationKey, FactoredObservationDistribution],
        default_distribution: FactoredObservationDistribution,
    ):
        distributions_by_key = {
            key: self._flatten_component_distributions(distribution)
            for key, distribution in distributions.items()
        }
        default_distributions = self._flatten_component_distributions(
            default_distribution
        )
        self.model = IndependentComponentObservationModel(
            distributions_by_key=distributions_by_key,
            default_distributions=default_distributions,
        )

    @staticmethod
    def _flatten_component_distributions(
        distribution: FactoredObservationDistribution,
    ) -> dict[str, ObservationDistribution]:
        flattened = {"global_traffic": distribution.global_distribution}
        flattened.update({
            f"host:{host}": value
            for host, value in distribution.host_distributions.items()
        })
        flattened.update({
            f"process:{process}": value
            for process, value in distribution.process_distributions.items()
        })
        return flattened

    def sample(self, key: ObservationKey) -> FactoredOTObservation:
        flattened = self.model.sample(key=key)
        return _unflatten_observation(flattened)

    def prob(self, observation: FactoredOTObservation, key: ObservationKey) -> float:
        flattened = _flatten_observation(observation)
        return self.model.prob(observation=flattened, key=key)

    def log_prob(
        self,
        observation: FactoredOTObservation,
        key: ObservationKey,
    ) -> float:
        flattened = _flatten_observation(observation)
        return self.model.log_prob(observation=flattened, key=key)


class _JointFactoredBackend:
    def __init__(
        self,
        distributions: dict[ObservationKey, ObservationDistribution],
        default_distribution: ObservationDistribution,
    ):
        self.model = JointObservationModel(
            distributions_by_key=distributions,
            default_distribution=default_distribution,
        )

    def sample(self, key: ObservationKey) -> FactoredOTObservation:
        return self.model.sample(key=key)

    def prob(self, observation: FactoredOTObservation, key: ObservationKey) -> float:
        return self.model.prob(observation=observation, key=key)

    def log_prob(
        self,
        observation: FactoredOTObservation,
        key: ObservationKey,
    ) -> float:
        return self.model.log_prob(observation=observation, key=key)


class FactoredOTObservationModel(ObservationModel):
    def __init__(
        self,
        distributions: dict[ObservationKey, FactoredObservationDistribution] | None = None,
        default_distribution: FactoredObservationDistribution | None = None,
        *,
        backend: FactoredObservationBackend | None = None,
    ):
        if backend is not None:
            self.backend = backend
            return

        if distributions is None or default_distribution is None:
            raise ValueError(
                "Either backend or both distributions/default_distribution must be provided"
            )

        self.backend = _IndependentFactoredBackend(
            distributions=distributions,
            default_distribution=default_distribution,
        )

    @classmethod
    def from_independent(
        cls,
        distributions: dict[ObservationKey, FactoredObservationDistribution],
        default_distribution: FactoredObservationDistribution,
    ) -> "FactoredOTObservationModel":
        return cls(
            backend=_IndependentFactoredBackend(
                distributions=distributions,
                default_distribution=default_distribution,
            )
        )

    @classmethod
    def from_joint(
        cls,
        distributions: dict[ObservationKey, ObservationDistribution],
        default_distribution: ObservationDistribution,
    ) -> "FactoredOTObservationModel":
        return cls(
            backend=_JointFactoredBackend(
                distributions=distributions,
                default_distribution=default_distribution,
            )
        )

    def sample(
        self,
        state: FactoredOTState,
        action: DefenderAction | None,
    ) -> FactoredOTObservation:
        key = self._key_from_attacker_action(
            attacker_action=state.attacker_action_state,
        )

        return self.backend.sample(key=key)

    def prob(
        self,
        observation: FactoredOTObservation,
        state: FactoredOTState,
        action: DefenderAction | None,
    ) -> float:
        key = self._key_from_attacker_action(
            attacker_action=state.attacker_action_state,
        )
        return self.backend.prob(observation=observation, key=key)

    def log_prob(
        self,
        observation: FactoredOTObservation,
        state: FactoredOTState,
        action: DefenderAction | None,
    ) -> float:
        key = self._key_from_attacker_action(
            attacker_action=state.attacker_action_state,
        )
        return self.backend.log_prob(observation=observation, key=key)

    def _key_from_attacker_action(
        self,
        attacker_action: AttackerActionState,
    ) -> ObservationKey:
        if not attacker_action.valid:
            return self.idle_key()

        return ObservationKey(
            action_type=attacker_action.action_type,
            target_host=attacker_action.target_host,
            target_process=attacker_action.target_process,
        )

    @staticmethod
    def idle_key() -> ObservationKey:
        return ObservationKey(
            action_type=AttackerActionType.IDLE,
            target_host=None,
            target_process=None,
        )
