from abc import ABC, abstractmethod


class ObservationModel(ABC):
    @abstractmethod
    def sample(
        self,
        state,
        action,
    ):
        raise NotImplementedError