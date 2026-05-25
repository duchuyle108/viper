from typing import Mapping, Protocol, TypeVar


KeyT = TypeVar("KeyT")
ObservationT = TypeVar("ObservationT")


class JointDistribution(Protocol[ObservationT]):
    def sample(self) -> ObservationT:
        ...

    def prob(self, observation: ObservationT) -> float:
        ...

    def log_prob(self, observation: ObservationT) -> float:
        ...


class JointObservationModel:
    def __init__(
        self,
        distributions_by_key: Mapping[KeyT, JointDistribution[ObservationT]],
        default_distribution: JointDistribution[ObservationT],
    ):
        self.distributions_by_key = dict(distributions_by_key)
        self.default_distribution = default_distribution

    def sample(self, key: KeyT) -> ObservationT:
        distribution = self.distributions_by_key.get(
            key,
            self.default_distribution,
        )
        return distribution.sample()

    def prob(self, observation: ObservationT, key: KeyT) -> float:
        distribution = self.distributions_by_key.get(
            key,
            self.default_distribution,
        )
        return distribution.prob(observation)

    def log_prob(self, observation: ObservationT, key: KeyT) -> float:
        distribution = self.distributions_by_key.get(
            key,
            self.default_distribution,
        )
        return distribution.log_prob(observation)
