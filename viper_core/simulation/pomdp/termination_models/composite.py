from .base import TerminationModel


class CompositeTerminationModel(
    TerminationModel
):
    def __init__(
        self,
        termination_models,
    ):
        self.termination_models = (
            termination_models
        )

    def reset(self):
        for model in self.termination_models:
            model.reset()

    def is_terminal(
        self,
        state,
        action,
        next_state,
        step_count: int,
    ) -> bool:
        return any(
            model.is_terminal(
                state=state,
                action=action,
                next_state=next_state,
                step_count=step_count,
            )
            for model in self.termination_models
        )