from abc import ABC, abstractmethod


class DiscreteKernel(ABC):
    @abstractmethod
    def weight(
        self,
        distance: int,
        bandwidth: int,
    ) -> float:
        raise NotImplementedError


class DiscreteUniformKernel(DiscreteKernel):
    def weight(
        self,
        distance: int,
        bandwidth: int,
    ) -> float:
        if bandwidth <= 0:
            raise ValueError("bandwidth must be positive")

        if abs(distance) > bandwidth:
            return 0.0

        return 1.0 / ((2 * bandwidth) + 1)


class DiscreteQuadraticKernel(DiscreteKernel):
    def weight(
        self,
        distance: int,
        bandwidth: int,
    ) -> float:
        if bandwidth <= 0:
            raise ValueError("bandwidth must be positive")

        scaled_distance = distance / bandwidth

        if abs(scaled_distance) > 1.0:
            return 0.0

        return 1.0 - (scaled_distance ** 2)
