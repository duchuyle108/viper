from abc import ABC, abstractmethod
from pathlib import Path


class BaseModel(ABC):
    @abstractmethod
    def fit(
        self,
        data: dict[str, dict[str, list[int]]],
    ) -> None:
        pass

    @abstractmethod
    def probability(
        self,
        action: str,
        component: str,
        value: int,
    ) -> float:
        pass

    @abstractmethod
    def log_probability(
        self,
        action: str,
        component: str,
        value: int,
    ) -> float:
        pass

    @abstractmethod
    def save_to_json(
        self,
        output_dir: str | Path,
    ) -> None:
        pass

    @classmethod
    @abstractmethod
    def load_from_json(
        cls,
        input_dir: str | Path,
    ):
        pass