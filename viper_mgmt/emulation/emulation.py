import json
import shutil
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import yaml

from viper_mgmt.emulation.emulation_config import EmulationConfig, Endpoint
from viper_mgmt.emulation.helpers.constants import EmulationConstants
from viper_mgmt.emulation.helpers.helpers import EmulationHelpers
from viper_mgmt.utils.logger.logger import Logger
from viper_mgmt.utils.logger.subprocess import run_cmd_stream_to_logger


class Emulation:
    """
    Single emulation instance.

    Persistent state is stored in meta.yaml.
    """

    def __init__(self, scenario_id: int, emulation_id: int) -> None:
        self.config = EmulationConfig(int(scenario_id), int(emulation_id))

        meta = self._load_meta()
        changed = False

        if "created_at" not in meta:
            meta["created_at"] = EmulationHelpers.utc_now_iso()
            changed = True

        if "status" not in meta:
            meta["status"] = "created"
            changed = True

        if changed:
            self._save_meta(meta)

    def _load_meta(self) -> dict[str, Any]:
        return yaml.safe_load(
            self.config.meta_path.read_text(encoding="utf-8")
        ) or {}

    def _save_meta(self, meta: dict[str, Any]) -> None:
        meta = dict(meta)
        meta["updated_at"] = EmulationHelpers.utc_now_iso()

        EmulationHelpers.atomic_write_text(
            self.config.meta_path,
            yaml.safe_dump(meta, sort_keys=False),
        )

    def load_metadata(self) -> dict[str, Any]:
        return self._load_meta()

    def status(self) -> str:
        return str(self._load_meta().get("status", "unknown"))

    def set_status(self, status: str, **extra: Any) -> None:
        meta = self._load_meta()
        meta["status"] = status

        for key, value in extra.items():
            meta[key] = value

        self._save_meta(meta)

    def create_logging(self):
        log_dir = self.config.logs_dir.resolve()

        emu_logger, handler = Logger.get_emulation_logger_filtered(
            scenario_id=self.config.scenario_id,
            emulation_id=self.config.emulation_id,
            emu_log_dir=log_dir,
        )

        return emu_logger, handler

    def delete_logging(self, handler) -> None:
        Logger.detach_handler(handler)

    def render(self, force: bool = False) -> None:
        logger, handler = self.create_logging()

        try:
            logger.info("Rendering emulation files")

            self.config.rendered_dir.mkdir(parents=True, exist_ok=True)
            self.config.logs_dir.mkdir(parents=True, exist_ok=True)
            self.config.data_dir.mkdir(parents=True, exist_ok=True)

            files_exist = (
                self.config.topo_path.exists()
                and self.config.deploy_script_path.exists()
                and self.config.destroy_script_path.exists()
            )

            if files_exist and not force:
                self._validate_rendered()

                if self.status() != "rendered":
                    self.set_status(
                        "rendered",
                        last_rendered_at=EmulationHelpers.utc_now_iso(),
                    )

                logger.info("Rendered files already exist and validated OK")
                return

            scenario = EmulationHelpers.load_scenario_yaml(
                int(self.config.scenario_id)
            )
            templates = scenario["templates"]

            topo_template_path = (
                EmulationConstants.DEFAULT_REPO_ROOT
                / Path(templates["topology"])
            ).resolve()
            deploy_template_path = (
                EmulationConstants.DEFAULT_REPO_ROOT
                / Path(templates["deploy_script"])
            ).resolve()
            destroy_template_path = (
                EmulationConstants.DEFAULT_REPO_ROOT
                / Path(templates["destroy_script"])
            ).resolve()

            topo_text = EmulationHelpers.render_placeholders(
                topo_template_path.read_text(encoding="utf-8"),
                int(self.config.emulation_id),
            ).replace("\r\n", "\n")

            deploy_text = EmulationHelpers.render_placeholders(
                deploy_template_path.read_text(encoding="utf-8"),
                int(self.config.emulation_id),
            ).replace("\r\n", "\n")

            destroy_text = EmulationHelpers.render_placeholders(
                destroy_template_path.read_text(encoding="utf-8"),
                int(self.config.emulation_id),
            ).replace("\r\n", "\n")

            EmulationHelpers.atomic_write_text(self.config.topo_path, topo_text)
            EmulationHelpers.atomic_write_text(
                self.config.deploy_script_path,
                deploy_text,
            )
            EmulationHelpers.atomic_write_text(
                self.config.destroy_script_path,
                destroy_text,
            )

            EmulationHelpers.ensure_executable(self.config.deploy_script_path)
            EmulationHelpers.ensure_executable(self.config.destroy_script_path)

            self._validate_rendered()
            self.set_status(
                "rendered",
                last_rendered_at=EmulationHelpers.utc_now_iso(),
            )

            logger.info("Rendered emulation files successfully")

        finally:
            self.delete_logging(handler)

    def _validate_rendered(self) -> None:
        missing = []

        if not self.config.topo_path.exists():
            missing.append(str(self.config.topo_path))

        if not self.config.deploy_script_path.exists():
            missing.append(str(self.config.deploy_script_path))

        if not self.config.destroy_script_path.exists():
            missing.append(str(self.config.destroy_script_path))

        if missing:
            raise FileNotFoundError(
                "Missing rendered artefacts:\n  - " + "\n  - ".join(missing)
            )

        topo_text = self.config.topo_path.read_text(encoding="utf-8")
        deploy_text = self.config.deploy_script_path.read_text(encoding="utf-8")
        destroy_text = self.config.destroy_script_path.read_text(encoding="utf-8")

        if "{{emu_id}}" in topo_text:
            raise ValueError(
                f"Placeholder '{{emu_id}}' not replaced in: {self.config.topo_path}"
            )

        if "{{emu_id}}" in deploy_text:
            raise ValueError(
                f"Placeholder '{{emu_id}}' not replaced in: {self.config.deploy_script_path}"
            )

        if "{{emu_id}}" in destroy_text:
            raise ValueError(
                f"Placeholder '{{emu_id}}' not replaced in: {self.config.destroy_script_path}"
            )

        if not topo_text.strip():
            raise ValueError(f"Rendered topology is empty: {self.config.topo_path}")

        if not deploy_text.startswith("#!"):
            raise ValueError(
                f"deploy.sh missing shebang: {self.config.deploy_script_path}"
            )

        if not destroy_text.startswith("#!"):
            raise ValueError(
                f"destroy.sh missing shebang: {self.config.destroy_script_path}"
            )

    def deploy(self) -> None:
        logger, handler = self.create_logging()

        try:
            logger.info("Deploying the emulation infrastructure")

            if self.status() != "rendered":
                logger.info("Emulation not in rendered state; rendering now")
                self.render(force=False)

            self._validate_rendered()

            run_cmd_stream_to_logger(
                logger,
                ["bash", str(self.config.deploy_script_path)],
                cwd=self.config.rendered_dir,
            )

            self.set_status(
                "running",
                last_deployed_at=EmulationHelpers.utc_now_iso(),
            )

            logger.info("Emulation deployed successfully")

        finally:
            self.delete_logging(handler)

    def destroy(self) -> None:
        logger, handler = self.create_logging()

        try:
            logger.info("Destroying the emulation infrastructure")

            if self.status() == "stopped":
                logger.info("Emulation already stopped; nothing to do")
                return

            if self.status() not in ("rendered", "running"):
                raise RuntimeError(
                    "Emulation must be in rendered or running state to destroy "
                    f"(current: {self.status()})"
                )

            if not self.config.destroy_script_path.exists():
                logger.info("Destroy script missing; rendering now")
                self.render(force=False)

            run_cmd_stream_to_logger(
                logger,
                ["bash", str(self.config.destroy_script_path)],
                cwd=self.config.rendered_dir,
            )

            self.set_status(
                "stopped",
                last_destroyed_at=EmulationHelpers.utc_now_iso(),
            )

            logger.info("Emulation destroyed successfully")

        finally:
            self.delete_logging(handler)

    def delete(self) -> None:
        logger, handler = self.create_logging()

        try:
            logger.info("Deleting the emulation directory")

            if self.status() == "running":
                raise RuntimeError(
                    "Refusing to delete a running emulation. Destroy it first."
                )

            if self.config.emu_dir.exists():
                shutil.rmtree(self.config.emu_dir)
                logger.info("Emulation directory deleted: %s", self.config.emu_dir)

        finally:
            self.delete_logging(handler)

    def _post_json(
        self,
        url: str,
        payload: dict[str, Any] | None = None,
        timeout_s: float = 30.0,
    ) -> dict[str, Any]:
        body = json.dumps(payload or {}).encode("utf-8")

        request = Request(
            url=url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=timeout_s) as response:
                raw = response.read().decode("utf-8").strip()

                if not raw:
                    return {}

                return json.loads(raw)

        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"HTTP error calling {url}: {exc.code} {exc.reason}; body={detail}"
            ) from exc

        except URLError as exc:
            raise RuntimeError(f"Network error calling {url}: {exc}") from exc

        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Invalid JSON returned by {url}") from exc

    def _observation_path(self) -> Path:
        return self.config.data_dir / "observation.json"

    def _load_observation_store(self) -> dict[str, Any]:
        path = self._observation_path()

        if not path.exists():
            return {
                "scenario_id": self.config.scenario_id,
                "emulation_id": self.config.emulation_id,
                "observations": [],
            }

        raw = json.loads(path.read_text(encoding="utf-8"))

        if not isinstance(raw, dict):
            raise ValueError(f"Invalid observation store format: {path}")

        if "observations" not in raw or not isinstance(raw["observations"], list):
            raise ValueError(
                f"Invalid observation store format: missing observations list in {path}"
            )

        return raw

    def _append_observation(self, record: dict[str, Any]) -> Path:
        store = self._load_observation_store()
        store["observations"].append(record)

        path = self._observation_path()

        EmulationHelpers.atomic_write_text(
            path,
            json.dumps(store, indent=2) + "\n",
        )

        return path

    def _select_observer(self) -> Endpoint:
        observer = self.config.defender or self.config.watcher

        if observer is None:
            raise RuntimeError("No defender or watcher endpoint available")

        if not observer.has_api:
            raise RuntimeError(f"Observer endpoint has no API: {observer.name}")

        return observer

    def execute(self, n_steps: int, step_duration: float) -> Path:
        if n_steps <= 0:
            raise ValueError("n_steps must be > 0")

        if step_duration <= 0:
            raise ValueError("step_duration must be > 0")

        logger, handler = self.create_logging()

        try:
            if self.status() != "running":
                raise RuntimeError(
                    "Emulation must be in running state before execute() "
                    f"(current: {self.status()})"
                )

            if self.config.attacker is None:
                raise RuntimeError("No attacker endpoint available")

            if not self.config.attacker.has_api:
                raise RuntimeError("Attacker endpoint has no API")

            observer = self._select_observer()

            logger.info(
                "Starting execution: n_steps=%s, step_duration=%s, observer=%s",
                n_steps,
                step_duration,
                observer.name,
            )

            attacker_start_url = f"{self.config.attacker.base_url}/start-step"
            observer_start_url = f"{observer.base_url}/start-step"
            observer_stop_url = f"{observer.base_url}/stop-step"

            output_path = self._observation_path()

            for step_idx in range(1, n_steps + 1):
                logger.info("Starting step %s/%s", step_idx, n_steps)

                step_started_at = EmulationHelpers.utc_now_iso()
                t0 = time.monotonic()

                observer_start_response = self._post_json(
                    observer_start_url,
                    payload={"step": step_idx},
                )
                attacker_start_response = self._post_json(
                    attacker_start_url,
                    payload={"step": step_idx},
                )

                elapsed = time.monotonic() - t0
                remaining = step_duration - elapsed

                if remaining > 0:
                    time.sleep(remaining)

                observer_stop_response = self._post_json(
                    observer_stop_url,
                    payload={"step": step_idx},
                )
                step_finished_at = EmulationHelpers.utc_now_iso()

                step_record = {
                    "step": step_idx,
                    "started_at": step_started_at,
                    "finished_at": step_finished_at,
                    "attacker": {
                        "start_step_response": attacker_start_response,
                    },
                    observer.name: {
                        "start_step_response": observer_start_response,
                        "stop_step_response": observer_stop_response,
                    },
                }

                output_path = self._append_observation(step_record)

                logger.info(
                    "Completed step %s/%s; appended observation to %s",
                    step_idx,
                    n_steps,
                    output_path,
                )

            return output_path

        finally:
            self.delete_logging(handler)