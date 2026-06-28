import random

from ..mdp.states import AttackerActionType, AttackerActionState, FactoredOTState
from .base import ActionFeatures, AdaptiveBasePolicy


class OpportunisticLearnerPolicy(AdaptiveBasePolicy):
    def sample_action(self, state: FactoredOTState) -> AttackerActionState:
        actions = self._valid_actions(state)
        idle = actions[0]
        non_idle = actions[1:]

        # Hard bias: if we already have kill-chain actions, avoid scan actions.
        chain_actions = [
            action
            for action in non_idle
            if action.action_type
            in {
                AttackerActionType.EXPLOIT_HOST,
                AttackerActionType.INSPECT_HOST,
                AttackerActionType.TAMPER_PROCESS,
            }
        ]
        candidate_actions = chain_actions if chain_actions else non_idle

        if random.random() < self._idle_probability(state):
            return idle

        def score(features: ActionFeatures, _state: FactoredOTState) -> float:
            action_type = features.action.action_type.value
            anti_interrupt = 1.0 - min(1.0, features.host_interrupt + features.process_interrupt)

            if action_type == "tamper_process":
                impact = (0.35 * features.host_value) + (0.65 * features.process_value)
                return 4.0 + impact + (1.5 * anti_interrupt)

            if action_type == "inspect_host":
                return 2.0 + (0.6 * features.host_rank) + (0.5 * features.host_value)

            if action_type == "exploit_host":
                return (
                    1.5
                    + (0.5 * features.host_rank)
                    + (0.8 * features.host_value * features.exploit_success)
                    + (0.3 * anti_interrupt)
                )

            if action_type == "scan_host":
                return 1.0 + (0.4 * features.host_rank) + (0.3 * features.host_uncertainty)

            if action_type == "scan_network":
                return 0.8 + (0.6 * features.host_uncertainty)

            return 0.1

        weights = []
        for action in candidate_actions:
            features = self._features(action, state)
            weight = max(0.01, score(features, state))
            weight *= self._redundancy_factor(action, state)
            weights.append(weight)
        return random.choices(candidate_actions, weights=weights, k=1)[0]
