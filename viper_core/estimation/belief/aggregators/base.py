from abc import ABC, abstractmethod

import numpy as np


class BeliefAggregator(ABC):
    @abstractmethod
    def output_size(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def aggregate(
        self,
        states: list[object],
        weights: list[float],
    ) -> np.ndarray:
        raise NotImplementedError
