import logging


class ContextLoggerAdapter(logging.LoggerAdapter):
    def process(self, msg, kwargs):
        extra = kwargs.get("extra", {})
        extra.update(self.extra)
        kwargs["extra"] = extra
        return msg, kwargs

def emulation_adapter(logger: logging.Logger, *, scenario_id: int, emulation_id: int) -> logging.LoggerAdapter:
    return ContextLoggerAdapter(logger, {"scenario_id": int(scenario_id), "emulation_id": int(emulation_id)})