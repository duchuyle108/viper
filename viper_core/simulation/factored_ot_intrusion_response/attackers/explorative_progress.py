import random

from ..mdp.states import AttackerActionType, AttackerActionState, FactoredOTState, HostState
from .base import ActionFeatures, AdaptiveBasePolicy


class ExplorativeProgressPolicy(AdaptiveBasePolicy):
    def sample_action(self, state: FactoredOTState) -> AttackerActionState:
        actions = self._valid_actions(state)
        idle = actions[0]
        non_idle = actions[1:]

        # Hard constraint: delay tamper until broad host exploration.
        scanned_or_better = sum(
            1
            for host_state in state.host_states.values()
            if host_state in {HostState.SCANNED, HostState.EXPLOITED, HostState.INSPECTED}
        )
        min_hosts_before_tamper = max(1, len(self.config.hosts) - 1)

        candidate_actions = non_idle
        if scanned_or_better < min_hosts_before_tamper:
            candidate_actions = [
                action
                for action in non_idle
                if action.action_type != AttackerActionType.TAMPER_PROCESS
            ] or non_idle

        # Slightly higher idle early to emphasize exploration setup phase.
        early_idle_boost = 0.10 if scanned_or_better < min_hosts_before_tamper else 0.0
        if random.random() < min(0.95, self._idle_probability(state) + early_idle_boost):
            return idle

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

        weights = []
        for action in candidate_actions:
            features = self._features(action, state)
            weight = max(0.01, score(features, state))
            weight *= self._redundancy_factor(action, state)
            weights.append(weight)
        return random.choices(candidate_actions, weights=weights, k=1)[0]
