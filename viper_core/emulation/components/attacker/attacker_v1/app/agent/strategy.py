import random
from copy import deepcopy

from app.core.config import ATTACKER_STEALTH_LEVEL, ATTACKER_STRATEGY

CURRENT_MODE = {
    "strategy": ATTACKER_STRATEGY,
    "stealth_level": ATTACKER_STEALTH_LEVEL,
}


def set_mode(
    strategy: str,
    stealth_level: int | None = None,
) -> dict:
    if strategy not in {
        "manual",
        "random",
    }:
        raise ValueError(
            "strategy must be manual or random"
        )

    CURRENT_MODE["strategy"] = strategy
    CURRENT_MODE["stealth_level"] = stealth_level

    return get_mode()


def get_mode() -> dict:
    return deepcopy(CURRENT_MODE)


def resolve_stealth_level(
    requested_level: int | None = None,
) -> int:
    if requested_level is not None:
        return requested_level

    if CURRENT_MODE["stealth_level"] is not None:
        return CURRENT_MODE["stealth_level"]

    return random.randint(1, 3)