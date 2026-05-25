from abc import ABC, abstractmethod


class TransitionModel(ABC):
    @abstractmethod
    def sample(
        self,
        state,
        action,
    ):
        raise NotImplementedError

    def probability(
        self,
        state,
        action,
        next_state,
    ) -> float:
        raise NotImplementedError