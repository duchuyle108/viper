from __future__ import annotations

from typing import Any

from app.agent.agent import AttackerAction
from .base import AttackerStrategy


class IdleStrategy(AttackerStrategy):
    name = "idle"

    def generate_action(
        self,
        action_space: list[dict[str, Any]],
        state: dict[str, Any] | None = None,
    ) -> AttackerAction:
        return AttackerAction(action_type="idle")
