import random

from ..mdp.states import FactoredOTState
from .base import AttackerPolicy
from .common import is_initial_state


class MixturePolicy(AttackerPolicy):
    def __init__(
        self,
        weighted_policies: list[tuple[AttackerPolicy, float]],
        sticky_per_episode: bool = True,
    ):
        if not weighted_policies:
            raise ValueError("weighted_policies must not be empty")

        for _, weight in weighted_policies:
            if weight <= 0:
                raise ValueError("all policy weights must be positive")

        self.weighted_policies = weighted_policies
        self.sticky_per_episode = sticky_per_episode
        self.current_policy: AttackerPolicy | None = None

    def sample_action(self, state: FactoredOTState):
        if not self.sticky_per_episode:
            return self._sample_policy().sample_action(state)

        if self.current_policy is None or is_initial_state(state):
            self.current_policy = self._sample_policy()

        return self.current_policy.sample_action(state)

    def _sample_policy(self) -> AttackerPolicy:
        policies = [policy for policy, _ in self.weighted_policies]
        weights = [weight for _, weight in self.weighted_policies]
        return random.choices(
            population=policies,
            weights=weights,
            k=1,
        )[0]
