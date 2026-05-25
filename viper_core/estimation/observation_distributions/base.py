from abc import ABC, abstractmethod
import math


class ObservationDistribution(ABC):
    def __init__(self, support: list, probabilities: list[float]):
        if len(support) != len(probabilities):
            raise ValueError("support and probabilities must have the same length")

        if len(support) == 0:
            raise ValueError("support must not be empty")

        if any(probability < 0.0 for probability in probabilities):
            raise ValueError("probabilities must be non-negative")

        total_probability = sum(probabilities)

        if total_probability <= 0.0:
            raise ValueError("probabilities must sum to a positive value")

        self.support = list(support)
        self.probabilities = [
            probability / total_probability
            for probability in probabilities
        ]

    @abstractmethod
    def prob(self, observation) -> float:
        raise NotImplementedError

    def log_prob(self, observation) -> float:
        probability = self.prob(observation=observation)

        if probability <= 0.0:
            return -math.inf

        return math.log(probability)

    @abstractmethod
    def sample(self):
        raise NotImplementedError
