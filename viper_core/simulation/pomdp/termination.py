from abc import ABC, abstractmethod


class TerminationModel(ABC):
    @abstractmethod
    def is_terminal(
        self,
        state,
    ) -> bool:
        raise NotImplementedError