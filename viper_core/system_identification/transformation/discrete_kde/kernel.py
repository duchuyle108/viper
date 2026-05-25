class DiscreteQuadraticKernel:
    def __init__(self, h: int) -> None:
        if h < 0:
            raise ValueError("Bandwidth h must be non-negative")

        self.h = h

    def weight(self, distance: int) -> float:
        if self.h == 0:
            return 1.0 if distance == 0 else 0.0

        if abs(distance) > self.h:
            return 0.0

        x = distance / (self.h + 1)

        return 1.0 - (x * x)