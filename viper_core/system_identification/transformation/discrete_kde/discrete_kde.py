import json
import math
from pathlib import Path

from viper_core.system_identification.transformation.base_model.base_model import BaseModel
from viper_core.system_identification.transformation.discrete_kde.config import (
    DEFAULT_EPSILON,
)
from viper_core.system_identification.transformation.discrete_kde.kernel import (
    DiscreteQuadraticKernel,
)


class DiscreteKDEModel:
    def __init__(self, h: int, epsilon: float = 1e-12) -> None:
        self.h = h
        self.epsilon = epsilon
        self.kernel = DiscreteQuadraticKernel(h)

    def fit(self, observations: list[int]) -> dict[str, float]:
        if not observations:
            return {}

        support = sorted(set(observations))
        probabilities = {value: 0.0 for value in support}

        for observation in observations:
            weights = {
                value: self.kernel.weight(value - observation)
                for value in support
            }
            normaliser = sum(weights.values())

            for value, weight in weights.items():
                probabilities[value] += (
                    weight / normaliser / len(observations)
                )

        total = sum(probabilities.values())

        return {
            str(value): probability / total
            for value, probability in probabilities.items()
            if probability > 0.0
        }

    def log_probabilities(
        self,
        distribution: dict[str, float],
    ) -> dict[str, float]:
        return {
            value: math.log(max(probability, self.epsilon))
            for value, probability in distribution.items()
        }