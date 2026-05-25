import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from viper_mgmt.emulation.helpers.constants import EmulationConstants


class EmulationHelpers:
    @staticmethod
    def utc_now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def atomic_write_text(path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)

        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(path)

    @staticmethod
    def render_placeholders(text: str, emulation_id: int) -> str:
        return text.replace("{{emu_id}}", str(int(emulation_id)))

    @staticmethod
    def ensure_executable(path: Path) -> None:
        mode = path.stat().st_mode
        os.chmod(path, mode | 0o100)

    @staticmethod
    def run_cmd(
        cmd: list[str],
        log_path: Path,
        cwd: Path | None = None,
    ) -> None:
        log_path.parent.mkdir(parents=True, exist_ok=True)

        with log_path.open("a", encoding="utf-8") as file:
            file.write(f"\n[{EmulationHelpers.utc_now_iso()}] RUN: {' '.join(cmd)}\n")
            file.flush()

            proc = subprocess.Popen(
                cmd,
                cwd=str(cwd) if cwd else None,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )

            assert proc.stdout is not None

            for line in proc.stdout:
                print(line, end="")
                file.write(line)
                file.flush()

            rc = proc.wait()

        if rc != 0:
            raise RuntimeError(
                f"Command failed ({rc}): {' '.join(cmd)}. See {log_path}"
            )

    @staticmethod
    def load_scenario_yaml(scenario_id: int) -> dict[str, Any]:
        scenario_dirname = f"{EmulationConstants.SCENARIO_DIR_PREFIX}{int(scenario_id)}"

        scenario_path = (
            EmulationConstants.DEFAULT_REPO_ROOT
            / EmulationConstants.SCENARIOS_DIR
            / scenario_dirname
            / EmulationConstants.SCENARIO_TEMPLATE_DIR
            / EmulationConstants.SCENARIO_YAML_FILENAME
        )

        if not scenario_path.exists():
            raise FileNotFoundError(f"Scenario YAML not found: {scenario_path}")

        data = yaml.safe_load(scenario_path.read_text(encoding="utf-8"))

        if not isinstance(data, dict):
            raise ValueError(f"Invalid scenario YAML: {scenario_path}")

        return data

    @staticmethod
    def emulation_dir(scenario_id: int, emulation_id: int) -> Path:
        scenario_dirname = f"{EmulationConstants.SCENARIO_DIR_PREFIX}{int(scenario_id)}"

        return (
            EmulationConstants.DEFAULT_RUN_PATH
            / scenario_dirname
            / str(int(emulation_id))
        )