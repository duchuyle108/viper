import math
from typing import Mapping, TypeVar

from viper_core.estimation.observation_distributions import ObservationDistribution


KeyT = TypeVar("KeyT")
ComponentT = TypeVar("ComponentT")


class IndependentComponentObservationModel:
    def __init__(
        self,
        distributions_by_key: Mapping[KeyT, Mapping[ComponentT, ObservationDistribution]],
        default_distributions: Mapping[ComponentT, ObservationDistribution],
    ):
        if not default_distributions:
            raise ValueError("default_distributions must not be empty")

        self.distributions_by_key = {
            key: dict(component_distributions)
            for key, component_distributions in distributions_by_key.items()
        }
        self.default_distributions = dict(default_distributions)
        self.components = tuple(self.default_distributions.keys())
        self._prob_cache: dict[tuple[object, tuple[tuple[object, int], ...]], float] = {}
        self._log_prob_cache: dict[
            tuple[object, tuple[tuple[object, int], ...]], float
        ] = {}
        self._cache_max_size = 8192

    def _cache_key(
        self,
        observation: Mapping[ComponentT, int],
        key: KeyT,
    ) -> tuple[object, tuple[tuple[object, int], ...]]:
        return (
            key,
            tuple(
                (component, int(observation[component]))
                for component in self.components
            ),
        )

    def sample(self, key: KeyT) -> dict[ComponentT, int]:
        distributions = self.distributions_by_key.get(
            key,
            self.default_distributions,
        )

        return {
            component: distribution.sample()
            for component, distribution in distributions.items()
        }

    def prob(self, observation: Mapping[ComponentT, int], key: KeyT) -> float:
        cache_key = self._cache_key(observation=observation, key=key)
        cached = self._prob_cache.get(cache_key)
        if cached is not None:
            return cached

        distributions = self.distributions_by_key.get(
            key,
            self.default_distributions,
        )

        value = 1.0
        for component, distribution in distributions.items():
            component_value = observation[component]
            value *= distribution.prob(component_value)
            if value <= 0.0:
                break

        if len(self._prob_cache) >= self._cache_max_size:
            self._prob_cache.clear()
        self._prob_cache[cache_key] = value

        return value

    def log_prob(self, observation: Mapping[ComponentT, int], key: KeyT) -> float:
        cache_key = self._cache_key(observation=observation, key=key)
        cached = self._log_prob_cache.get(cache_key)
        if cached is not None:
            return cached

        distributions = self.distributions_by_key.get(
            key,
            self.default_distributions,
        )

        value = 0.0
        for component, distribution in distributions.items():
            component_value = observation[component]
            component_log_prob = distribution.log_prob(component_value)
            if component_log_prob == -math.inf:
                if len(self._log_prob_cache) >= self._cache_max_size:
                    self._log_prob_cache.clear()
                self._log_prob_cache[cache_key] = -math.inf
                return -math.inf
            value += component_log_prob

        if len(self._log_prob_cache) >= self._cache_max_size:
            self._log_prob_cache.clear()
        self._log_prob_cache[cache_key] = value

        return value
