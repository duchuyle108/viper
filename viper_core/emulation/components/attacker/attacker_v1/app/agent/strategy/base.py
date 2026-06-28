from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from app.agent.agent import AttackerAction


class AttackerStrategy(ABC):
    name: str

    @abstractmethod
    def generate_action(
        self,
        action_space: list[dict[str, Any]],
        state: dict[str, Any] | None = None,
    ) -> AttackerAction:
        raise NotImplementedError
