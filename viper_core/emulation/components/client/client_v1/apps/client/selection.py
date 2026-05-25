import random

from models import Host


def choose_host(
    hosts: list[Host],
) -> Host:
    weights = [host.weight for host in hosts]

    return random.choices(
        hosts,
        weights=weights,
        k=1,
    )[0]


def choose_weighted_action(actions: list[tuple[str, int]]) -> str:
    names = [name for name, _ in actions]
    weights = [weight for _, weight in actions]

    return random.choices(names, weights=weights, k=1)[0]