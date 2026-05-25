from pathlib import Path
from typing import Any

from stable_baselines3 import PPO

from viper_core.agents.common.interfaces import Policy


class PPOPolicy(Policy):
    def __init__(
        self,
        model: PPO,
    ):
        self.model = model

    def predict(
        self,
        observation: Any,
        deterministic: bool = True,
    ) -> Any:
        action, _state = self.model.predict(
            observation,
            deterministic=deterministic,
        )

        return action

    def save(self, path: Path) -> None:
        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.model.save(path)

    @classmethod
    def load(
        cls,
        path: Path,
    ) -> "PPOPolicy":
        model = PPO.load(path)

        return cls(model)