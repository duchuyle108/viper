import logging

from common.logging.logging import configure_component_logging


def build_logger(
    name: str,
    log_file_path: str | None = None,
    log_level: str = "INFO",
) -> logging.Logger:
    return configure_component_logging(
        component_name=name,
        log_file_path=log_file_path,
        log_level=log_level,
    )
