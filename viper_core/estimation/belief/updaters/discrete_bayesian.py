from .base import BeliefUpdater


class BayesianBeliefUpdater(BeliefUpdater):
    def __init__(
        self,
        states,
        simulation_env,
        observation_model,
        prior=None,
    ):
        super().__init__(
            simulation_env=simulation_env,
            observation_model=observation_model,
        )
        self.states = states
        self.prior = prior
        self.belief = {}

    def reset(self):
        if self.prior is not None:
            raw = {
                state: float(self.prior.get(state, 0.0))
                for state in self.states
            }
            total = sum(raw.values())
            if total > 0.0:
                self.belief = {
                    state: value / total
                    for state, value in raw.items()
                }
                return
            # Fallback to uniform when prior is invalid.

        probability = 1.0 / len(self.states)
        self.belief = {
            state: probability
            for state in self.states
        }

    def update(
        self,
        action,
        observation,
    ):
        new_belief = {}

        for next_state in self.states:
            probability = 0.0

            for state in self.states:
                transition_probability = (
                    self.simulation_env.transition_model.probability(
                        state=state,
                        action=action,
                        next_state=next_state,
                    )
                )

                likelihood = self._observation_prob(
                    observation=observation,
                    state=next_state,
                    action=action,
                )

                probability += (
                    likelihood
                    * transition_probability
                    * self.belief[state]
                )

            new_belief[next_state] = probability

        normaliser = sum(new_belief.values())

        if normaliser == 0.0:
            self.belief = new_belief
            return

        self.belief = {
            state: probability / normaliser
            for state, probability in new_belief.items()
        }

    def get_belief(self):
        return self.belief
