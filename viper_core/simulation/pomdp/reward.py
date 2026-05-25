from abc import ABC, abstractmethod


class RewardModel(ABC):
    @abstractmethod
    def reward(
        self,
        state,
        action,
        next_state,
    ) -> float:
        raise NotImplementedError