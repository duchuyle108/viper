from .base import TerminationModel


class StateBasedTerminationModel(TerminationModel):
    def __init__(
        self,
        termination_function,
    ):
        self.termination_function = (
            termination_function
        )

    def is_terminal(
        self,
        state,
        action,
        next_state,
        step_count: int,
    ) -> bool:
        return self.termination_function(
            state=state,
            action=action,
            next_state=next_state,
            step_count=step_count,
        )