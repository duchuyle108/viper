from typing import Protocol, TypeVar


KeyT = TypeVar("KeyT")
ObservationT = TypeVar("ObservationT")


class KeyedObservationModel(Protocol[KeyT, ObservationT]):
    def sample(self, key: KeyT) -> ObservationT:
        ...

    def prob(self, observation: ObservationT, key: KeyT) -> float:
        ...

    def log_prob(self, observation: ObservationT, key: KeyT) -> float:
        ...
