from collections import deque

import gymnasium as gym
import numpy as np
from gymnasium import spaces


class ObservationStackingEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(
        self,
        env: gym.Env,
        n_obs: int,
    ):
        super().__init__()

        if n_obs <= 0:
            raise ValueError("n_obs must be positive")
        if not isinstance(env.observation_space, spaces.Box):
            raise TypeError("ObservationStackingEnv requires a Box observation space")

        self.env = env
        self.n_obs = n_obs
        self.action_space = env.action_space

        base_space = env.observation_space
        self._base_shape = tuple(base_space.shape)
        self._base_dtype = base_space.dtype

        low = np.repeat(base_space.low[np.newaxis, ...], n_obs, axis=0)
        high = np.repeat(base_space.high[np.newaxis, ...], n_obs, axis=0)
        self.observation_space = spaces.Box(
            low=low.reshape(-1),
            high=high.reshape(-1),
            dtype=base_space.dtype,
        )

        self._history: deque[np.ndarray] = deque(maxlen=n_obs)

    def reset(self, *, seed=None, options=None):
        observation, info = self.env.reset(seed=seed, options=options)
        observation = self._as_array(observation)

        self._history.clear()
        for _ in range(self.n_obs):
            self._history.append(observation.copy())

        return self._stacked_observation(), info

    def step(self, action):
        observation, reward, terminated, truncated, info = self.env.step(action)
        self._history.append(self._as_array(observation))
        return self._stacked_observation(), reward, terminated, truncated, info

    def render(self):
        return self.env.render()

    def close(self):
        return self.env.close()

    def _stacked_observation(self) -> np.ndarray:
        return np.concatenate(list(self._history), axis=0).astype(self._base_dtype)

    def _as_array(self, observation) -> np.ndarray:
        return np.asarray(observation, dtype=self._base_dtype).reshape(self._base_shape)
