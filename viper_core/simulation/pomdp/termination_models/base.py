from abc import ABC, abstractmethod


class TerminationModel(ABC):
    def reset(self):
        pass

    @abstractmethod
    def is_terminal(
        self,
        state,
        action,
        next_state,
        step_count: int,
    ) -> bool:
        raise NotImplementedError