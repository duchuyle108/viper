from pathlib import Path
from typing import Any

from sb3_contrib import RecurrentPPO

from viper_core.agents.common.interfaces import Policy


class RecurrentPPOPolicy(Policy):
    def __init__(
        self,
        model: RecurrentPPO,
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
        path.parent.mkdir(parents=True, exist_ok=True)
        self.model.save(path)

    @classmethod
    def load(
        cls,
        path: Path,
    ) -> "RecurrentPPOPolicy":
        model = RecurrentPPO.load(path)
        return cls(model)
