from dataclasses import dataclass


@dataclass
class Particle:
    state: object
    weight: float = 1.0
