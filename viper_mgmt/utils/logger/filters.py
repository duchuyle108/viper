import logging


class EmulationFilter(logging.Filter):
    def __init__(self, scenario_id: int, emulation_id: int) -> None:
        super().__init__()
        self.scenario_id = int(scenario_id)
        self.emulation_id = int(emulation_id)

    def filter(self, record: logging.LogRecord) -> bool:
        return (
            getattr(record, "scenario_id", None) == self.scenario_id
            and getattr(record, "emulation_id", None) == self.emulation_id
        )