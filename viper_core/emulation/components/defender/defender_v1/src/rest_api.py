from dataclasses import dataclass
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException

from defender import Defender  # local import


@dataclass
class RestAPIConfig:
    host: str = "0.0.0.0"
    port: int = 8080

class RestAPI:
    """
    One-level routes only:

      GET  /health
      GET  /ips
      POST /start-step
      POST /stop-step
    """

    def __init__(self, defender: Defender, cfg: Optional[RestAPIConfig] = None) -> None:
        self.defender = defender
        self.cfg = cfg or RestAPIConfig()
        self.app = FastAPI(title="ViPER Defender v1 API", version="1.0.0")
        self._mount_routes()

    def _mount_routes(self) -> None:
        app = self.app

        @app.get("/health")
        def health() -> Dict[str, Any]:
            return {"ok": True}

        @app.get("/status")
        def status() -> Dict[str, Any]:
            return self.defender.status()

        @app.get("/ips")
        def ips() -> Dict[str, Any]:
            # manager can read, but not set
            return {
                "supervisory_host_ips": self.defender.get_supervisory_host_ips(),
                "enterprise_subnet": self.defender.cfg.enterprise_subnet,
                "supervisory_subnet": self.defender.cfg.supervisory_subnet,
                "control_subnet": self.defender.cfg.control_subnet,
            }

        @app.post("/start-step")
        def start_step() -> Dict[str, Any]:
            try:
                return self.defender.start_step()
            except RuntimeError as e:
                raise HTTPException(status_code=409, detail=str(e))
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))

        @app.post("/stop-step")
        def stop_step() -> Dict[str, Any]:
            try:
                return self.defender.stop_step()
            except RuntimeError as e:
                raise HTTPException(status_code=409, detail=str(e))
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))