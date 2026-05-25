import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Optional, Tuple

from viper_mgmt.utils.logger.contexts import emulation_adapter
from viper_mgmt.utils.logger.filters import EmulationFilter


class Logger:
    @staticmethod
    def setup_root_logging(
        log_dir: Path,
        filename: str = "log.txt",
        echo: bool = True,
        level: int = logging.INFO,
        rotation_time: str = "midnight",
        backup_count: int = 0,
    ) -> None:
        """
        Create root logger (CLI entrypoint)

        :param log_dir: root logging directory
        :param filename: filename to log
        :param echo: whether to log to console
        :param level: logging level
        :param rotation_time: time interval between log file rotation
        :param backup_count: the number of backups to keep
        """
        log_dir.mkdir(parents=True, exist_ok=True)

        root_logger = logging.getLogger()
        root_logger.setLevel(level)
        fmt = logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s")

        file_path = (log_dir / filename).resolve()
        # Setup log file
        if not any(getattr(h, "baseFilename", None) == str(file_path) for h in root_logger.handlers):
            fh = TimedRotatingFileHandler(
                filename=str(file_path),
                when=rotation_time,
                backupCount=backup_count,
                encoding="utf-8",
                utc=True,  # keep timestamps consistent across environments
            )
            fh.setFormatter(fmt)
            root_logger.addHandler(fh)

        # Setup console log
        if echo and not any(isinstance(h, logging.StreamHandler) for h in root_logger.handlers):
            sh = logging.StreamHandler()
            sh.setFormatter(fmt)
            root_logger.addHandler(sh)

    @staticmethod
    def get_module_logger(name: str) -> logging.Logger:
        return logging.getLogger(name)

    @staticmethod
    def attach_emulation_file_handler_filtered(
        scenario_id: int,
        emulation_id: int,
        log_dir: Path,
        filename: str = "log.txt",
        level: int = logging.INFO,
        rotation_time: str = "midnight",
        backup_count: int = 0,
    ) -> logging.Handler:
        """
        Setup a new handler for each emulation, which has their own log files
        """
        log_dir.mkdir(parents=True, exist_ok=True)
        path = (log_dir / filename).resolve()

        root_logger = logging.getLogger()
        root_logger.setLevel(min(root_logger.level, level))

        # avoid duplicates
        for h in root_logger.handlers:
            if getattr(h, "baseFilename", None) == str(path):
                return h

        fmt = logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s")

        fh = TimedRotatingFileHandler(
            filename=str(path),
            when=rotation_time,
            backupCount=backup_count,
            encoding="utf-8",
            utc=True,
        )
        fh.setLevel(level)
        fh.setFormatter(fmt)
        fh.addFilter(EmulationFilter(int(scenario_id), int(emulation_id)))

        root_logger.addHandler(fh)
        return fh

    @staticmethod
    def get_emulation_logger_filtered(
        scenario_id: int,
        emulation_id: int,
        emu_log_dir: Path,
        filename: str = "log.txt",
        level: int = logging.INFO,
        rotation_time: str = "midnight",
        backup_count: int = 14,
    ) -> Tuple[logging.Logger, logging.Handler]:
        """
        To setting up a logger for emulation operations.
        - Propagating log messages to the root logger
        - Adding a filtering handler to storing logs from each emulation to its own log file
        """
        handler = Logger.attach_emulation_file_handler_filtered(
            scenario_id=int(scenario_id),
            emulation_id=int(emulation_id),
            log_dir=Path(emu_log_dir),
            filename=filename,
            level=level,
            rotation_time=rotation_time,
            backup_count=backup_count,
        )

        base = logging.getLogger(f"viper.emu.s{int(scenario_id)}.{int(emulation_id)}")
        base.setLevel(level)
        base.propagate = True

        return emulation_adapter(base, scenario_id=int(scenario_id), emulation_id=int(emulation_id)), handler

    @staticmethod
    def detach_handler(handler: Optional[logging.Handler]) -> None:
        if handler is None:
            return
        root = logging.getLogger()
        try:
            root.removeHandler(handler)
        finally:
            try:
                handler.close()
            except Exception:
                pass