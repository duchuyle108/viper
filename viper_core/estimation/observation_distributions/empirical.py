import random

from .base import ObservationDistribution


class EmpiricalObservationDistribution(ObservationDistribution):
    def __init__(
        self,
        support: list[int],
        probabilities: list[float],
    ):
        super().__init__(support=support, probabilities=probabilities)
        self._likelihood_map = dict(
            zip(
                self.support,
                self.probabilities,
                strict=True,
            )
        )

    def prob(self, observation) -> float:
        return self._likelihood_map.get(int(observation), 0.0)

    def sample(self):
        return random.choices(
            population=self.support,
            weights=self.probabilities,
            k=1,
        )[0]
