from pathlib import Path
from typing import Any

import yaml

from viper_mgmt.emulation.helpers.constants import EmulationConstants
from viper_mgmt.emulation.helpers.helpers import EmulationHelpers


class Endpoint:
    def __init__(
        self,
        name: str,
        mgmt_ipv4: str,
        proto: str | None = None,
        port: int | None = None,
    ) -> None:
        self.name = str(name)
        self.mgmt_ipv4 = str(mgmt_ipv4)
        self.proto = str(proto) if proto else None
        self.port = int(port) if port is not None else None

    @property
    def has_api(self) -> bool:
        return self.proto is not None and self.port is not None

    @property
    def base_url(self) -> str:
        if not self.has_api:
            raise ValueError(f"Endpoint has no API: {self.name}")
        return f"{self.proto}://{self.mgmt_ipv4}:{self.port}"

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "mgmt_ipv4": self.mgmt_ipv4,
        }

        if self.has_api:
            data["api"] = {
                "proto": self.proto,
                "port": self.port,
                "base_url": self.base_url,
            }

        return data


class EmulationConfig:
    """
    Persistent configuration for one emulation run.

    Supports optional core agents:
      - defender
      - attacker
      - watcher

    Other nodes can be placed under extras.
    """

    def __init__(self, scenario_id: int, emulation_id: int) -> None:
        self.scenario_id = int(scenario_id)
        self.emulation_id = int(emulation_id)

        self.emu_dir = EmulationHelpers.emulation_dir(
            self.scenario_id,
            self.emulation_id,
        ).resolve()
        self.meta_path = (
            self.emu_dir / EmulationConstants.META_YAML_FILENAME
        ).resolve()

        if self.meta_path.exists():
            self._load_from_meta(self.meta_path)
        else:
            self._create_and_save()

    @staticmethod
    def create_new(scenario_id: int, emulation_id: int) -> "EmulationConfig":
        cfg = EmulationConfig.__new__(EmulationConfig)
        cfg.scenario_id = int(scenario_id)
        cfg.emulation_id = int(emulation_id)
        cfg.emu_dir = EmulationHelpers.emulation_dir(
            cfg.scenario_id,
            cfg.emulation_id,
        ).resolve()
        cfg.meta_path = (
            cfg.emu_dir / EmulationConstants.META_YAML_FILENAME
        ).resolve()

        if cfg.meta_path.exists():
            raise FileExistsError(f"Emulation already exists: {cfg.meta_path}")

        cfg._create_and_save()
        return cfg

    @staticmethod
    def load_existing(scenario_id: int, emulation_id: int) -> "EmulationConfig":
        cfg = EmulationConfig.__new__(EmulationConfig)
        cfg.scenario_id = int(scenario_id)
        cfg.emulation_id = int(emulation_id)
        cfg.emu_dir = EmulationHelpers.emulation_dir(
            cfg.scenario_id,
            cfg.emulation_id,
        ).resolve()
        cfg.meta_path = (
            cfg.emu_dir / EmulationConstants.META_YAML_FILENAME
        ).resolve()

        if not cfg.meta_path.exists():
            raise FileNotFoundError(f"meta.yaml not found: {cfg.meta_path}")

        cfg._load_from_meta(cfg.meta_path)
        return cfg

    def _create_and_save(self) -> None:
        scenario = EmulationHelpers.load_scenario_yaml(self.scenario_id)

        containerlab = scenario["containerlab"]
        mgmt_endpoints = scenario.get("mgmt_endpoints", {})

        self.lab_name = EmulationHelpers.render_placeholders(
            containerlab["lab_name"],
            self.emulation_id,
        )
        topo_filename = EmulationHelpers.render_placeholders(
            containerlab["topo_filename"],
            self.emulation_id,
        )

        self.rendered_dir = (
            self.emu_dir / EmulationConstants.RENDERED_DIRNAME
        ).resolve()
        self.logs_dir = (
            self.emu_dir / EmulationConstants.LOGS_DIRNAME
        ).resolve()
        self.data_dir = (
            self.emu_dir / EmulationConstants.DATA_DIRNAME
        ).resolve()

        self.rendered_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.topo_path = (self.rendered_dir / topo_filename).resolve()
        self.deploy_script_path = (
            self.rendered_dir / EmulationConstants.RENDERED_DEPLOY_SH
        ).resolve()
        self.destroy_script_path = (
            self.rendered_dir / EmulationConstants.RENDERED_DESTROY_SH
        ).resolve()

        self._build_endpoints(mgmt_endpoints)

        meta = self.to_meta_dict()
        meta["status"] = "created"
        meta["created_at"] = EmulationHelpers.utc_now_iso()
        meta["updated_at"] = EmulationHelpers.utc_now_iso()

        EmulationHelpers.atomic_write_text(
            self.meta_path,
            yaml.safe_dump(meta, sort_keys=False),
        )

    def _load_from_meta(self, meta_path: Path) -> None:
        raw = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}

        self.scenario_id = int(raw["scenario_id"])
        self.emulation_id = int(raw["emu_id"])

        self.lab_name = raw["containerlab"]["lab_name"]
        self.topo_path = Path(raw["containerlab"]["topology_path"]).resolve()

        paths = raw["paths"]
        self.emu_dir = Path(paths["emu_dir"]).resolve()
        self.rendered_dir = Path(paths["rendered_dir"]).resolve()
        self.logs_dir = Path(paths["logs_dir"]).resolve()
        self.data_dir = Path(paths["data_dir"]).resolve()
        self.deploy_script_path = Path(paths["deploy_script"]).resolve()
        self.destroy_script_path = Path(paths["destroy_script"]).resolve()

        self.endpoints = {}
        self.extras = {}

        for name, endpoint_raw in raw.get("endpoints", {}).items():
            endpoint = self._build_endpoint(name, endpoint_raw)
            if endpoint is not None:
                self.endpoints[name] = endpoint

        for name, endpoint_raw in raw.get("extras", {}).items():
            endpoint = self._build_endpoint(name, endpoint_raw)
            if endpoint is not None:
                self.extras[name] = endpoint

        self.defender = self.endpoints.get("defender")
        self.attacker = self.endpoints.get("attacker")
        self.watcher = self.endpoints.get("watcher")

    def _build_endpoints(self, mgmt_endpoints: dict[str, Any]) -> None:
        self.endpoints: dict[str, Endpoint] = {}
        self.extras: dict[str, Endpoint] = {}

        for name in ("defender", "attacker", "watcher"):
            endpoint = self._build_endpoint(name, mgmt_endpoints.get(name))
            if endpoint is not None:
                self.endpoints[name] = endpoint

        for name, raw in mgmt_endpoints.get("extras", {}).items():
            endpoint = self._build_endpoint(name, raw)
            if endpoint is not None:
                self.extras[name] = endpoint

        self.defender = self.endpoints.get("defender")
        self.attacker = self.endpoints.get("attacker")
        self.watcher = self.endpoints.get("watcher")

    def _build_endpoint(self, name: str, raw: Any) -> Endpoint | None:
        if raw is None or raw == "None":
            return None

        if not isinstance(raw, dict):
            raise ValueError(f"Invalid endpoint definition for {name}: {raw}")

        if "mgmt_ipv4" not in raw:
            raise ValueError(f"Endpoint missing mgmt_ipv4: {name}")

        api = raw.get("api")

        return Endpoint(
            name=name,
            mgmt_ipv4=EmulationHelpers.render_placeholders(
                str(raw["mgmt_ipv4"]),
                self.emulation_id,
            ),
            proto=api.get("proto") if isinstance(api, dict) else None,
            port=api.get("port") if isinstance(api, dict) else None,
        )

    def to_meta_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "emu_id": self.emulation_id,
            "containerlab": {
                "lab_name": self.lab_name,
                "topology_path": str(self.topo_path),
            },
            "endpoints": {
                name: endpoint.to_dict()
                for name, endpoint in self.endpoints.items()
            },
            "extras": {
                name: endpoint.to_dict()
                for name, endpoint in self.extras.items()
            },
            "paths": {
                "emu_dir": str(self.emu_dir),
                "rendered_dir": str(self.rendered_dir),
                "logs_dir": str(self.logs_dir),
                "data_dir": str(self.data_dir),
                "deploy_script": str(self.deploy_script_path),
                "destroy_script": str(self.destroy_script_path),
            },
        }