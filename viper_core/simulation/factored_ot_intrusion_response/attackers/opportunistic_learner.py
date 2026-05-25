from ..mdp.states import AttackerActionState, FactoredOTState
from .base import ActionFeatures, AdaptiveBasePolicy


class OpportunisticLearnerPolicy(AdaptiveBasePolicy):
    def sample_action(self, state: FactoredOTState) -> AttackerActionState:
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

        return self.choose_action(state=state, score_fn=score)
