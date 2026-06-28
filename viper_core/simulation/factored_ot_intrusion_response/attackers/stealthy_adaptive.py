import random

from ..mdp.config import FactoredOTPOMDPConfig
from ..mdp.states import AttackerActionState, AttackerActionType, FactoredOTState
from .base import ActionFeatures, AdaptiveBasePolicy


class StealthyAdaptivePolicy(AdaptiveBasePolicy):
    def __init__(
        self,
        config: FactoredOTPOMDPConfig,
        host_values: dict[str, float] | None = None,
        process_values: dict[str, float] | None = None,
    ):
        super().__init__(
            config=config,
            host_values=host_values,
            process_values=process_values,
            base_idle_probability=0.35,
            min_idle_probability=0.15,
            max_idle_probability=0.90,
            idle_progress_slope=0.25,
            idle_interrupt_slope=0.55,
        )

    def sample_action(self, state: FactoredOTState) -> AttackerActionState:
        actions = self._valid_actions(state)
        idle = actions[0]
        non_idle = actions[1:]

        # Hard constraint: avoid high-interruption targets unless there are no alternatives.
        interruption_threshold = 0.40
        low_risk_actions = []
        for action in non_idle:
            features = self._features(action, state)
            combined_interrupt = features.host_interrupt + features.process_interrupt
            if combined_interrupt <= interruption_threshold:
                low_risk_actions.append(action)

        candidate_actions = low_risk_actions or non_idle

        # Stealth behavior idles more under pressure.
        extra_idle = 0.12 if (low_risk_actions and len(low_risk_actions) < len(non_idle)) else 0.0
        if random.random() < min(0.98, self._idle_probability(state) + extra_idle):
            return idle

        def score(features: ActionFeatures, current_state: FactoredOTState) -> float:
            action_type = features.action.action_type.value
            progress = self._state_progress(current_state)
            anti_interrupt = 1.0 - min(1.0, features.host_interrupt + features.process_interrupt)
            stealth_penalty = 0.6 * (1.0 - anti_interrupt)

            if action_type == "tamper_process":
                return (
                    0.6
                    + (2.0 * progress)
                    + (0.35 * features.process_value)
                    - stealth_penalty
                )

            if action_type == "inspect_host":
                return 1.2 + (0.5 * features.host_rank) + (0.2 * progress) - (0.2 * stealth_penalty)

            if action_type == "exploit_host":
                return (
                    1.0
                    + (0.45 * features.host_rank)
                    + (0.45 * features.exploit_success)
                    - (0.3 * stealth_penalty)
                )

            if action_type == "scan_host":
                return 1.1 + (0.3 * features.host_uncertainty) + (0.2 * features.host_rank)

            if action_type == "scan_network":
                return 0.9 + (0.5 * features.host_uncertainty)

            return 0.1

        weights = []
        for action in candidate_actions:
            features = self._features(action, state)
            weight = max(0.01, score(features, state))
            weight *= self._redundancy_factor(action, state)
            if action.action_type == AttackerActionType.TAMPER_PROCESS:
                weight *= 0.85
            weights.append(weight)
        return random.choices(candidate_actions, weights=weights, k=1)[0]
