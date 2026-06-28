from __future__ import annotations

from app.agent import get_attacker_agent
from .base import AttackerStrategy
from .idle import IdleStrategy
from .random import RandomStrategy


STRATEGY_FACTORIES: dict[str, type[AttackerStrategy]] = {
    IdleStrategy.name: IdleStrategy,
    RandomStrategy.name: RandomStrategy,
}


def build_strategy(name: str) -> AttackerStrategy:
    if name not in STRATEGY_FACTORIES:
        raise ValueError(f"unsupported strategy: {name}")
    return STRATEGY_FACTORIES[name]()


def set_mode(strategy: str, stealth_level: int | None = None) -> dict:
    return get_attacker_agent().set_mode(strategy=strategy, stealth_level=stealth_level)


def get_mode() -> dict:
    return get_attacker_agent().get_mode()


def resolve_stealth_level(requested_level: int | None = None) -> int:
    return get_attacker_agent().resolve_stealth_level(requested_level=requested_level)
