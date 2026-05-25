from viper_core.simulation.common.base import BaseEnv
from simulation.pomdp.initialisation import InitialStateSampler
from simulation.pomdp.observation import ObservationModel
from simulation.pomdp.reward import RewardModel
from simulation.pomdp.termination_models import TerminationModel
from simulation.pomdp.transition import TransitionModel


class POMDPEnv(BaseEnv):
    def __init__(
        self,
        transition_model: TransitionModel,
        observation_model: ObservationModel,
        reward_model: RewardModel,
        initial_state_sampler: InitialStateSampler,
        termination_model: TerminationModel | None = None,
        discount_factor: float = 1.0,
    ):
        if not 0.0 <= discount_factor <= 1.0:
            raise ValueError("discount_factor must be between 0 and 1")

        self.transition_model = transition_model
        self.observation_model = observation_model
        self.reward_model = reward_model
        self.initial_state_sampler = initial_state_sampler
        self.termination_model = termination_model
        self.discount_factor = discount_factor

        self.state = None
        self.observation = None
        self.step_count = 0
        self.cumulative_reward = 0.0

    def reset(self):
        self.state = self.initial_state_sampler.sample()
        self.step_count = 0
        self.cumulative_reward = 0.0

        if self.termination_model is not None:
            self.termination_model.reset()

        self.observation = self.sample_observation(
            state=self.state,
            action=None,
        )

        return self.observation, self._build_info()

    def step(self, action):
        old_state = self.state

        next_state = self.sample_transition(
            state=old_state,
            action=action,
        )

        reward = self.compute_reward(
            state=old_state,
            action=action,
            next_state=next_state,
        )

        self.state = next_state
        self.step_count += 1

        self.observation = self.sample_observation(
            state=self.state,
            action=action,
        )

        self.cumulative_reward += (
            self.discount_factor ** (self.step_count - 1)
        ) * reward

        terminated = self.is_terminal(
            state=old_state,
            action=action,
            next_state=next_state,
        )

        truncated = False

        return (
            self.observation,
            reward,
            terminated,
            truncated,
            self._build_info(),
        )

    def get_state(self):
        return self.state

    def get_observation(self):
        return self.observation

    def set_state(self, state):
        self.state = state
        self.observation = self.sample_observation(
            state=self.state,
            action=None,
        )

    def sample_transition(self, state, action):
        return self.transition_model.sample(
            state=state,
            action=action,
        )

    def sample_observation(self, state, action):
        return self.observation_model.sample(
            state=state,
            action=action,
        )

    def compute_reward(self, state, action, next_state) -> float:
        return self.reward_model.reward(
            state=state,
            action=action,
            next_state=next_state,
        )

    def is_terminal(self, state, action, next_state) -> bool:
        if self.termination_model is None:
            return False

        return self.termination_model.is_terminal(
            state=state,
            action=action,
            next_state=next_state,
            step_count=self.step_count,
        )

    def _build_info(self) -> dict:
        return {
            "state": self.state,
            "observation": self.observation,
            "step_count": self.step_count,
            "cumulative_reward": self.cumulative_reward,
        }