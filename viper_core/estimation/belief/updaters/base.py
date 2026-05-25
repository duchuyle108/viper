from abc import ABC, abstractmethod


class BeliefUpdater(ABC):
    def __init__(
        self,
        simulation_env,
        observation_model,
    ):
        self.simulation_env = simulation_env
        self.observation_model = observation_model

    @abstractmethod
    def reset(self):
        raise NotImplementedError

    @abstractmethod
    def update(
        self,
        action,
        observation,
    ):
        raise NotImplementedError

    @abstractmethod
    def get_belief(self):
        raise NotImplementedError

    def _observation_prob(
        self,
        observation,
        state,
        action,
    ) -> float:
        if hasattr(self.observation_model, "prob"):
            return float(
                self.observation_model.prob(
                    observation=observation,
                    state=state,
                    action=action,
                )
            )

        if hasattr(self.observation_model, "likelihood"):
            return float(
                self.observation_model.likelihood(
                    observation=observation,
                    state=state,
                    action=action,
                )
            )

        raise AttributeError(
            "observation_model must implement `prob(observation, state, action)` "
            "or legacy `likelihood(...)`."
        )
