from dataclasses import dataclass
from typing import Any, Dict, Mapping
import copy

from app.base_process.base_process import BaseProcess
from app.common.helpers import as_int, clamp, as_float


@dataclass(frozen=True)
class TankParams:
    min_level: int = 0
    max_level: int = 10000
    fill_rate: int = 10
    drain_rate: int = 10

    @staticmethod
    def from_cfg(cfg: Mapping[str, Any]) -> "TankParams":
        dp = cfg.get("dynamic_params", {}) or {}
        if not isinstance(dp, Mapping):
            raise TypeError("'dynamic_params' must be a mapping/dict.")

        min_level = as_int(dp.get("min_level"), name="dynamic_params.min_level", default=TankParams.min_level)
        max_level = as_int(dp.get("max_level"), name="dynamic_params.max_level", default=TankParams.max_level)
        fill_rate = as_int(dp.get("fill_rate"), name="dynamic_params.fill_rate", default=TankParams.fill_rate)
        drain_rate = as_int(dp.get("drain_rate"), name="dynamic_params.drain_rate", default=TankParams.drain_rate)

        if max_level <= min_level:
            raise ValueError("dynamic_params.max_level must be > dynamic_params.min_level.")
        if fill_rate < 0 or drain_rate < 0:
            raise ValueError("fill_rate and drain_rate must be >= 0.")

        return TankParams(
            min_level=min_level,
            max_level=max_level,
            fill_rate=fill_rate,
            drain_rate=drain_rate,
        )

    def to_dict(self) -> Dict[str, int]:
        return {
            "min_level": int(self.min_level),
            "max_level": int(self.max_level),
            "fill_rate": int(self.fill_rate),
            "drain_rate": int(self.drain_rate),
        }


@dataclass(frozen=True)
class TankState:
    level: int

    @staticmethod
    def from_cfg(cfg: Mapping[str, Any], *, params: TankParams) -> "TankState":
        st = cfg.get("state", {}) or {}
        if not isinstance(st, Mapping):
            raise TypeError("'state' must be a mapping/dict.")

        default_level = (params.min_level + params.max_level) // 2
        level = as_int(st.get("level"), name="state.level", default=default_level)
        level = clamp(level, params.min_level, params.max_level)

        return TankState(level=int(level))

    def to_dict(self) -> Dict[str, int]:
        return {"level": int(self.level)}


@dataclass(frozen=True)
class TankActuators:
    pump: int = 0
    valve: int = 1

    @staticmethod
    def from_cfg(cfg: Mapping[str, Any]) -> "TankActuators":
        act = cfg.get("actuators", {}) or {}
        if not isinstance(act, Mapping):
            raise TypeError("'actuators' must be a mapping/dict.")

        pump = as_int(act.get("pump"), name="actuators.pump", default=TankActuators.pump)
        valve = as_int(act.get("valve"), name="actuators.valve", default=TankActuators.valve)

        return TankActuators(
            pump=1 if pump else 0,
            valve=1 if valve else 0,
        )

    def to_dict(self) -> Dict[str, int]:
        return {
            "pump": int(self.pump),
            "valve": int(self.valve),
        }


class BasicWaterTank(BaseProcess):
    MODBUS_SCHEMA = {
        "input": {
            "level": {"type": "int", "unit": "mm", "address": 1},
            "level_pct": {"type": "int", "unit": "%", "address": 2},
        },
        "coils": {
            "pump": {"type": "bool", "address": 1},
            "valve": {"type": "bool", "address": 2},
        },
        "holding_registers": {},
    }

    def __init__(self, cfg: Mapping[str, Any]):
        super().__init__(cfg)
        self.apply_runtime_config(cfg)

    def apply_runtime_config(self, cfg: Mapping[str, Any]) -> None:
        if not isinstance(cfg, Mapping):
            raise TypeError(f"{self.__class__.__name__} expects cfg as a mapping/dict.")

        self.cfg = dict(cfg)
        name = str(cfg.get("name", self.__class__.__name__))
        idx = as_int(cfg.get("idx"), name="idx", default=0)
        time_interval = as_float(cfg.get("time_interval"), name="time_interval", default=0.1)
        if time_interval <= 0.0:
            raise ValueError("time_interval must be > 0 (seconds).")

        self.meta = type(self.meta)(name=name, idx=idx, time_interval=time_interval)
        self.params = TankParams.from_cfg(cfg)
        self.state = TankState.from_cfg(cfg, params=self.params)
        self.actuators = TankActuators.from_cfg(cfg)

        self._initial_params = copy.deepcopy(self.params)
        self._initial_state = copy.deepcopy(self.state)
        self._initial_actuators = copy.deepcopy(self.actuators)

    def tick(self) -> None:
        dt = as_float(
            self.meta.time_interval,
            name="meta.time_interval",
            default=1,
        )

        delta = dt * (
            self.actuators.pump * self.params.fill_rate
            - self.actuators.valve * self.params.drain_rate
        )

        new_level =clamp(
            self.state.level + delta,
            self.params.min_level,
            self.params.max_level,
        )

        self.state = TankState(level=int(new_level))

    def reset(self) -> None:
        self.params = copy.deepcopy(self._initial_params)
        self.state = copy.deepcopy(self._initial_state)
        self.actuators = copy.deepcopy(self._initial_actuators)

    def get_sensors(self) -> Dict[str, int]:
        level = int(self.state.level)
        span = self.params.max_level - self.params.min_level

        level_pct = 0 if span <= 0 else int(
            100 * (level - self.params.min_level) / span
        )

        return {
            "level": level,
            "level_pct": level_pct,
        }

    def set_actuators(self, updates: Mapping[str, Any]) -> None:
        if not isinstance(updates, Mapping):
            raise TypeError("set_actuators expects a mapping/dict.")

        cur = self.actuators.to_dict()

        for key, value in updates.items():
            if key not in ("pump", "valve"):
                raise KeyError(f"Unknown actuator '{key}' for BasicWaterTank.")
            cur[key] = value

        pump = as_int(
            cur.get("pump"),
            name="actuators.pump",
            default=self.actuators.pump,
        )

        valve = as_int(
            cur.get("valve"),
            name="actuators.valve",
            default=self.actuators.valve,
        )

        self.actuators = TankActuators(
            pump=1 if pump else 0,
            valve=1 if valve else 0,
        )

    def get_actuators(self) -> Dict[str, int]:
        return {
            "pump": int(self.actuators.pump),
            "valve": int(self.actuators.valve),
        }

    def info(self) -> Dict[str, Any]:
        return {
            "type": self.__class__.__name__,
            "name": self.meta.name,
            "idx": self.meta.idx,
            "time_interval": float(self.meta.time_interval),
            "state": self.state.to_dict(),
            "actuators": self.actuators.to_dict(),
            "dynamic_params": self.params.to_dict(),
            "sensors": self.get_sensors(),
            "modbus_schema": self.MODBUS_SCHEMA,
        }
