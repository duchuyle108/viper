import gymnasium as gym

from .interfaces import (
    ActionMapper,
    ObservationMapper,
)

class POMDPGymEnv(gym.Env):
    metadata = {
        "render_modes": [],
    }

    def __init__(
        self,
        env,
        action_mapper: ActionMapper,
        observation_mapper: ObservationMapper,
    ):
        super().__init__()

        self.env = env

        self.action_mapper = action_mapper
        self.observation_mapper = observation_mapper

        self.action_space = (
            self.action_mapper.action_space()
        )

        self.observation_space = (
            self.observation_mapper.observation_space()
        )

    def reset(
        self,
        *,
        seed=None,
        options=None,
    ):
        super().reset(seed=seed)

        observation, info = self.env.reset()

        return (
            self.observation_mapper.to_gym(
                observation,
            ),
            info,
        )

    def step(
        self,
        gym_action,
    ):
        action = self.action_mapper.from_gym(
            gym_action,
        )

        (
            observation,
            reward,
            terminated,
            truncated,
            info,
        ) = self.env.step(action)

        return (
            self.observation_mapper.to_gym(
                observation,
            ),
            reward,
            terminated,
            truncated,
            info,
        )

    def render(self):
        if hasattr(self.env, "print_state_table"):
            self.env.print_state_table()

        print()

        if hasattr(self.env, "print_observation_table"):
            self.env.print_observation_table()

    def close(self):
        pass