from abc import ABC, abstractmethod


class InitialStateSampler(ABC):
    @abstractmethod
    def sample(self):
        raise NotImplementedError