from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from app.common.helpers import as_int, as_float

@dataclass(frozen=True)
class ProcessMeta:
    name: str
    idx: int
    time_interval: float


class BaseProcess(ABC):
    """
    Base class for emulating a physical process
    """

    def __init__(self, cfg: Mapping[str, Any]):
        if not isinstance(cfg, Mapping):
            raise TypeError(f"{self.__class__.__name__} expects cfg as a mapping/dict.")

        self.cfg = dict(cfg)
        name = str(cfg.get("name", self.__class__.__name__))
        idx = as_int(cfg.get("idx"), name="idx", default=0)
        time_interval = as_float(cfg.get("time_interval"), name="time_interval", default=0.1)

        if time_interval <= 0.0:
            raise ValueError("time_interval must be > 0 (seconds).")

        self.meta = ProcessMeta(name=name, idx=idx, time_interval=time_interval)

    @abstractmethod
    def tick(self) -> None:
        """
        Present the dynamics of the physical process for one time step (of interval time_interval)
        Generate the new state based on the current state, actuators, and the dynamic parameters
        """
        raise NotImplementedError

    @abstractmethod
    def reset(self) -> None:
        """
        Reset the state and actuators of the process to the initial values
        """
        raise NotImplementedError

    @abstractmethod
    def get_sensors(self):
        """
        Get the sensor values of a physical process
        :return:
        """
        raise NotImplementedError

    @abstractmethod
    def get_actuators(self):
        """
        Get the actuator values of a physical process
        :return:
        """
        raise NotImplementedError

    @abstractmethod
    def set_actuators(self, updates: Mapping[str, Any]):
        raise NotImplementedError

    @abstractmethod
    def info(self):
        raise NotImplementedError
