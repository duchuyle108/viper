import random

from .base import ObservationDistribution


class HistogramObservationDistribution(ObservationDistribution):
    def __init__(
        self,
        support: list[float],
        probabilities: list[float],
    ):
        if len(support) < 2:
            raise ValueError("support must contain at least two values")

        ordered_pairs = sorted(
            zip(support, probabilities, strict=True),
            key=lambda item: item[0],
        )
        ordered_support = [value for value, _ in ordered_pairs]
        ordered_probabilities = [value for _, value in ordered_pairs]
        super().__init__(
            support=ordered_support,
            probabilities=ordered_probabilities,
        )

        self.bin_edges = self._build_edges(self.support)
        self.bin_widths = [
            upper - lower
            for lower, upper in zip(
                self.bin_edges[:-1],
                self.bin_edges[1:],
                strict=True,
            )
        ]
        self.bin_densities = [
            probability / width
            for probability, width in zip(
                self.probabilities,
                self.bin_widths,
                strict=True,
            )
        ]

    @staticmethod
    def _build_edges(support: list[float]) -> list[float]:
        edges: list[float] = []

        first_gap = support[1] - support[0]
        if first_gap <= 0.0:
            raise ValueError("support values must be strictly increasing")
        edges.append(support[0] - (first_gap / 2.0))

        for left, right in zip(
            support[:-1],
            support[1:],
            strict=True,
        ):
            if right <= left:
                raise ValueError("support values must be strictly increasing")
            edges.append((left + right) / 2.0)

        last_gap = support[-1] - support[-2]
        edges.append(support[-1] + (last_gap / 2.0))

        return edges

    def prob(self, observation) -> float:
        value = float(observation)

        for index, (lower, upper) in enumerate(
            zip(
                self.bin_edges[:-1],
                self.bin_edges[1:],
                strict=True,
            )
        ):
            in_bin = (
                lower <= value < upper
                if index < len(self.bin_edges) - 2
                else lower <= value <= upper
            )
            if in_bin:
                return self.bin_densities[index]

        return 0.0

    def sample(self):
        index = random.choices(
            population=list(range(len(self.support))),
            weights=self.probabilities,
            k=1,
        )[0]

        lower = self.bin_edges[index]
        upper = self.bin_edges[index + 1]
        return random.uniform(lower, upper)
