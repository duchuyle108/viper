from ..mdp.states import AttackerActionState, FactoredOTState
from .base import ActionFeatures, AdaptiveBasePolicy


class ExplorativeProgressPolicy(AdaptiveBasePolicy):
    def sample_action(self, state: FactoredOTState) -> AttackerActionState:
        def score(features: ActionFeatures, _state: FactoredOTState) -> float:
            action_type = features.action.action_type.value
            progress_term = 0.45 * features.host_rank
            exploration_term = 1.2 * features.host_uncertainty + 0.8 * features.process_uncertainty

            if action_type == "tamper_process":
                return 1.8 + progress_term + (0.4 * features.process_value) + exploration_term

            if action_type == "inspect_host":
                return 1.6 + progress_term + exploration_term

            if action_type == "exploit_host":
                return 1.4 + progress_term + (0.4 * features.exploit_success) + exploration_term

            if action_type == "scan_host":
                return 1.5 + progress_term + (1.1 * features.host_uncertainty)

            if action_type == "scan_network":
                return 1.2 + (1.4 * features.host_uncertainty)

            return 0.1

        return self.choose_action(state=state, score_fn=score)
