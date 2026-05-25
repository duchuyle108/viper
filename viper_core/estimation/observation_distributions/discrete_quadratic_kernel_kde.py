import random

from .base import ObservationDistribution
from .kernels import DiscreteQuadraticKernel


class DiscreteQuadraticKernelKDE(ObservationDistribution):
    def __init__(
        self,
        support: list[int],
        probabilities: list[float],
        bandwidth: int,
    ):
        super().__init__(support=support, probabilities=probabilities)

        if bandwidth <= 0:
            raise ValueError("bandwidth must be positive")
        self.bandwidth = bandwidth
        self.kernel = DiscreteQuadraticKernel()
        self._support_probability_by_value = {
            int(support_value): float(probability)
            for support_value, probability in zip(
                self.support,
                self.probabilities,
                strict=True,
            )
        }

        offsets = list(range(-bandwidth, bandwidth + 1))
        raw_weights = [
            self.kernel.weight(
                distance=offset,
                bandwidth=bandwidth,
            )
            for offset in offsets
        ]
        weights_sum = sum(raw_weights)
        self._offsets = offsets
        self._normalised_offset_weights = [
            weight / weights_sum
            for weight in raw_weights
        ]
        self._offset_weight_map = dict(
            zip(
                offsets,
                self._normalised_offset_weights,
                strict=True,
            )
        )
        self._prob_cache: dict[int, float] = {}
        self._prob_cache_max_size = 4096

    def prob(self, observation) -> float:
        observation = int(observation)
        cached = self._prob_cache.get(observation)
        if cached is not None:
            return cached

        value = 0.0
        # Equivalent re-ordering:
        # sum_c p(c) * K(observation - c) == sum_o K(o) * p(observation - o)
        # This reduces complexity from O(|support|) to O(2*bandwidth+1).
        for offset, offset_weight in self._offset_weight_map.items():
            value += (
                offset_weight
                * self._support_probability_by_value.get(observation - offset, 0.0)
            )

        if len(self._prob_cache) >= self._prob_cache_max_size:
            self._prob_cache.clear()
        self._prob_cache[observation] = value

        return value

    def sample(self):
        centre = random.choices(
            population=self.support,
            weights=self.probabilities,
            k=1,
        )[0]
        offset = random.choices(
            population=self._offsets,
            weights=self._normalised_offset_weights,
            k=1,
        )[0]
        return centre + offset
