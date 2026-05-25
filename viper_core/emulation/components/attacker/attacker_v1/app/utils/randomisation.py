import random


def choose(items: list):
    return random.choice(items)


def chance(probability: float) -> bool:
    return random.random() <= probability


def random_subset(items: list, min_count: int, max_count: int) -> list:
    if not items:
        return []

    count = random.randint(min_count, max_count)
    count = min(count, len(items))

    return random.sample(items, count)


def random_sequence(items: list, min_count: int, max_count: int) -> list:
    if not items:
        return []

    count = random.randint(min_count, max_count)

    return [
        random.choice(items)
        for _ in range(count)
    ]