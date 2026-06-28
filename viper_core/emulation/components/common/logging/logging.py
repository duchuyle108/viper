import logging
from pathlib import Path

DEFAULT_LOG_DIR = Path("/viper_tmp")


def get_default_log_file_path(component_name: str) -> str:
    safe_name = component_name.replace("/", ".")
    return str(DEFAULT_LOG_DIR / f"{safe_name}.log")


def configure_component_logging(
    component_name: str,
    log_file_path: str | None = None,
    log_level: str = "INFO",
) -> logging.Logger:
    logger = logging.getLogger(component_name)
    level = getattr(logging, log_level.upper(), logging.INFO)
    logger.setLevel(level)
    logger.propagate = False

    for handler in list(logger.handlers):
        logger.removeHandler(handler)

    path = Path(log_file_path or get_default_log_file_path(component_name))
    path.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s:%(levelname)s:%(name)s:%(message)s",
    )

    file_handler = logging.FileHandler(path, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(level)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    return logger


def set_component_log_level(component_name: str, log_level: str) -> None:
    logger = logging.getLogger(component_name)
    level = getattr(logging, log_level.upper(), logging.INFO)
    logger.setLevel(level)

    for handler in logger.handlers:
        handler.setLevel(level)
