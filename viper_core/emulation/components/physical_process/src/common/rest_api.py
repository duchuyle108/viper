import os
import json
import threading
from dataclasses import dataclass
from typing import Any, Dict, Optional, Callable

import uvicorn
from fastapi import FastAPI, HTTPException

from src.base_process.base_process import BaseProcess
from src.common.helpers import as_bool, as_int, as_str

@dataclass(frozen=True)
class RestApiConfig:
    """Runtime config for the REST API server."""
    active: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "info"

    @staticmethod
    def from_env() -> "RestApiConfig":
        """
        Reads REST config from REST_API_CONFIG_JSON env var.

        Example:
          REST_API_CONFIG_JSON='{"active":1,"host":"0.0.0.0","port":8000}'
        """
        raw = os.getenv("REST_API_CONFIG_JSON", "").strip()
        if not raw:
            return RestApiConfig()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid REST_API_CONFIG_JSON: {e}") from e

        if not isinstance(data, dict):
            raise ValueError("REST_API_CONFIG_JSON must decode to a JSON object")

        return RestApiConfig(
            active=as_bool(data.get("active"), name="rest_api_active",default=RestApiConfig.active),
            host=as_str(data.get("host"), name="host",default=RestApiConfig.host),
            port=as_int(data.get("port"), name="port",default=RestApiConfig.port),
            log_level=as_str(data.get("log_level"), name="log_level",default=RestApiConfig.log_level),
        )


class RestApiServer:
    """
    REST API wrapper around a BaseProcess, with optional locking and uvicorn startup.

    - GET  /info
    - GET  /sensors
    - POST /actuators
    - POST /reset
    """

    def __init__(
        self,
        process: BaseProcess,
        config: Optional[RestApiConfig] = None,
        lock: Optional[threading.RLock] = None,
    ) -> None:
        self._process = process
        self._config = config or RestApiConfig.from_env()
        self._lock = lock
        self._app = self._build_app()

    @property
    def app(self) -> FastAPI:
        return self._app

    @property
    def config(self) -> RestApiConfig:
        return self._config

    def _call(self, fn: Callable[..., Any], *args: Any, use_lock: bool = True, **kwargs: Any) -> Any:
        """
        Execute a process function and translate common errors to HTTP 400.
        If `use_lock` is True and a lock exists, runs under lock.
        """
        try:
            if use_lock and self._lock is not None:
                with self._lock:
                    return fn(*args, **kwargs)
            return fn(*args, **kwargs)
        except KeyError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        except (ValueError, TypeError) as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

    def _build_app(self) -> FastAPI:
        app = FastAPI(title="Physical Process API", version="0.1.0")

        @app.get("/info")
        def info() -> Dict[str, Any]:
            # Reads can be unlocked if you want; leaving locked by default for consistency.
            return self._call(self._process.info)

        @app.get("/sensors")
        def sensors() -> Dict[str, float]:
            return self._call(self._process.get_sensors)

        @app.post("/actuators")
        def set_actuators(actuators: Dict[str, Any]) -> Dict[str, str]:
            # Explicitly ensure POST uses the lock (your request).
            self._call(self._process.set_actuators, actuators, use_lock=True)
            return {"status": "ok"}

        @app.post("/reset")
        def reset() -> Dict[str, str]:
            # Reset changes state; keep it locked.
            self._call(self._process.reset, use_lock=True)
            return {"status": "ok"}

        return app

    def run(self) -> None:
        """
        Start uvicorn (blocking call). No-op if config.active is False.
        """
        if not self._config.active:
            return

        uvicorn.run(
            self._app,
            host=self._config.host,
            port=self._config.port,
            log_level=self._config.log_level,
        )

    def start(self) -> Optional[threading.Thread]:
        """
        Start uvicorn in a daemon thread. Returns the thread or None if inactive.
        """
        if not self._config.active:
            return None

        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        return t
