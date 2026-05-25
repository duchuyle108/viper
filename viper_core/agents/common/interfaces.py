from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class Policy(ABC):
    @abstractmethod
    def predict(
        self,
        observation: Any,
        deterministic: bool = True,
    ) -> Any:
        raise NotImplementedError

    @abstractmethod
    def save(self, path: Path) -> None:
        raise NotImplementedError


class Agent(ABC):
    @abstractmethod
    def train(self, train_envs: dict[str, Any]) -> Policy:
        raise NotImplementedError