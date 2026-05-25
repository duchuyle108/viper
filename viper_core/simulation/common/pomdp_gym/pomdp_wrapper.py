import warnings

from .pomdp_gym_env import POMDPGymEnv


class POMDPGymWrapper(POMDPGymEnv):
    def __init__(
        self,
        env,
        action_mapper,
        observation_mapper,
    ):
        warnings.warn(
            (
                "POMDPGymWrapper is deprecated. "
                "Use POMDPGymEnv instead."
            ),
            DeprecationWarning,
            stacklevel=2,
        )
        super().__init__(
            env=env,
            action_mapper=action_mapper,
            observation_mapper=observation_mapper,
        )
