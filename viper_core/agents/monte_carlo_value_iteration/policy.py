import json
from pathlib import Path
from typing import Any

import numpy as np

from viper_core.agents.common.interfaces import Policy


class MonteCarloValueIterationPolicy(Policy):
    def __init__(
        self,
        *,
        q_table: dict[tuple[int, ...], list[float]],
        observation_bin_width: float,
        default_action: int = 0,
    ):
        self.q_table = q_table
        self.observation_bin_width = float(observation_bin_width)
        self.default_action = int(default_action)

    def predict(
        self,
        observation: Any,
        deterministic: bool = True,
    ) -> Any:
        key = self.observation_to_key(
            observation=observation,
            observation_bin_width=self.observation_bin_width,
        )
        action_values = self.q_table.get(key)
        if action_values is None:
            return self.default_action
        return int(np.argmax(action_values))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "observation_bin_width": self.observation_bin_width,
            "default_action": self.default_action,
            "q_table": [
                {
                    "state_key": list(state_key),
                    "action_values": action_values,
                }
                for state_key, action_values in self.q_table.items()
            ],
        }
        with path.open("w") as file:
            json.dump(payload, file, indent=2)

    @classmethod
    def load(
        cls,
        path: Path,
    ) -> "MonteCarloValueIterationPolicy":
        with path.open("r") as file:
            payload = json.load(file)

        q_table = {
            tuple(int(value) for value in entry["state_key"]): [
                float(value) for value in entry["action_values"]
            ]
            for entry in payload["q_table"]
        }
        return cls(
            q_table=q_table,
            observation_bin_width=float(payload["observation_bin_width"]),
            default_action=int(payload["default_action"]),
        )

    @staticmethod
    def observation_to_key(
        *,
        observation: Any,
        observation_bin_width: float,
    ) -> tuple[int, ...]:
        values = np.asarray(observation, dtype=np.float32).reshape(-1)
        if observation_bin_width <= 0.0:
            raise ValueError("observation_bin_width must be positive")
        scaled = np.rint(values / observation_bin_width).astype(int)
        return tuple(int(value) for value in scaled.tolist())
