from __future__ import annotations

import random
from typing import Any

from app.agent.agent import AttackerAction
from .base import AttackerStrategy


class RandomStrategy(AttackerStrategy):
    name = "random"

    def generate_action(
        self,
        action_space: list[dict[str, Any]],
        state: dict[str, Any] | None = None,
    ) -> AttackerAction:
        if not action_space:
            return AttackerAction(action_type="idle")
        return AttackerAction.from_dict(random.choice(action_space))
