from .base import TerminationModel


class FixedHorizonTerminationModel(TerminationModel):
    def __init__(
        self,
        horizon: int,
    ):
        if horizon <= 0:
            raise ValueError(
                "horizon must be positive"
            )

        self.horizon = horizon

    def is_terminal(
        self,
        state,
        action,
        next_state,
        step_count: int,
    ) -> bool:
        return step_count >= self.horizon