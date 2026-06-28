import json
import os
from copy import deepcopy
from pathlib import Path
from threading import RLock
from typing import Any, Callable

from .validators import require_object


Validator = Callable[[dict[str, Any]], dict[str, Any]]



def _load_json_env(name: str, default: Any) -> Any:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return deepcopy(default)

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in environment variable: {name}") from exc



def _deep_merge(base: dict[str, Any], updates: dict[str, Any]) -> None:
    for key, value in updates.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
            continue
        base[key] = deepcopy(value)


class ConfigManager:
    """
    Manage component config with three runtime layers:
    - immutable config from env
    - runtime defaults from env
    - runtime overrides from a persisted file

    The effective runtime config is the merge of defaults and overrides.
    """

    def __init__(
        self,
        immutable_env_var: str,
        runtime_env_var: str,
        runtime_file_env_var: str = "RUNTIME_CONFIG_FILE_PATH",
        default_runtime_file_path: str = "/viper_tmp/runtime_config.json",
        validate_immutable: Validator | None = None,
        validate_runtime: Validator | None = None,
    ) -> None:
        self._immutable_env_var = immutable_env_var
        self._runtime_env_var = runtime_env_var
        self._runtime_file_env_var = runtime_file_env_var
        self._runtime_file_path = Path(os.getenv(runtime_file_env_var, default_runtime_file_path))
        self._validate_immutable = validate_immutable
        self._validate_runtime = validate_runtime
        self._lock = RLock()

        # Immutable config always comes from the deployment environment.
        immutable_cfg = require_object(_load_json_env(self._immutable_env_var, {}), self._immutable_env_var)
        # Runtime defaults come from the deployment environment.
        runtime_defaults = require_object(_load_json_env(self._runtime_env_var, {}), self._runtime_env_var)
        # Runtime overrides are the mutable values persisted by the component.
        runtime_overrides = self._load_runtime_file()

        self._immutable_config = self._apply_validator(immutable_cfg, self._validate_immutable, self._immutable_env_var)
        self._runtime_defaults = self._apply_validator(runtime_defaults, self._validate_runtime, self._runtime_env_var)
        self._runtime_overrides = require_object(runtime_overrides, str(self._runtime_file_path))
        # Effective runtime is what the component should actually use.
        self._runtime_effective = self._build_runtime_effective()

    def get_immutable(self) -> dict[str, Any]:
        with self._lock:
            return deepcopy(self._immutable_config)

    def get_runtime(self) -> dict[str, Any]:
        with self._lock:
            return deepcopy(self._runtime_effective)

    def get_runtime_defaults(self) -> dict[str, Any]:
        with self._lock:
            return deepcopy(self._runtime_defaults)

    def get_runtime_overrides(self) -> dict[str, Any]:
        with self._lock:
            return deepcopy(self._runtime_overrides)

    def get_runtime_file_path(self) -> str:
        return str(self._runtime_file_path)

    def update_runtime(self, updates: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(updates, dict):
            raise ValueError("runtime config updates must be an object")

        with self._lock:
            # Updates are applied to the persisted overrides, not directly to defaults.
            merged_overrides = deepcopy(self._runtime_overrides)
            _deep_merge(merged_overrides, updates)
            self._runtime_overrides = require_object(merged_overrides, str(self._runtime_file_path))
            self._runtime_effective = self._build_runtime_effective()
            self._persist_runtime_overrides()
            return deepcopy(self._runtime_effective)

    def replace_runtime(self, runtime_config: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(runtime_config, dict):
            raise ValueError("runtime config must be an object")

        with self._lock:
            # Replacing runtime means replacing the override layer.
            self._runtime_overrides = require_object(deepcopy(runtime_config), str(self._runtime_file_path))
            self._runtime_effective = self._build_runtime_effective()
            self._persist_runtime_overrides()
            return deepcopy(self._runtime_effective)

    def reset_runtime_to_defaults(self) -> dict[str, Any]:
        with self._lock:
            # Clearing overrides restores the runtime config back to env defaults.
            self._runtime_overrides = {}
            self._runtime_effective = self._build_runtime_effective()
            self._persist_runtime_overrides()
            return deepcopy(self._runtime_effective)

    def _build_runtime_effective(self) -> dict[str, Any]:
        # Effective runtime = env defaults merged with persisted overrides.
        merged_runtime = deepcopy(self._runtime_defaults)
        _deep_merge(merged_runtime, self._runtime_overrides)
        return self._apply_validator(merged_runtime, self._validate_runtime, self._runtime_env_var)

    def _load_runtime_file(self) -> dict[str, Any]:
        if not self._runtime_file_path.exists():
            return {}

        try:
            data = json.loads(self._runtime_file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in runtime config file: {self._runtime_file_path}") from exc
        return require_object(data, str(self._runtime_file_path))

    def _persist_runtime_overrides(self) -> None:
        self._runtime_file_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self._runtime_overrides, indent=2, sort_keys=True)
        self._runtime_file_path.write_text(f"{payload}\n", encoding="utf-8")
        # Keep the process environment aligned with the current effective runtime.
        os.environ[self._runtime_env_var] = json.dumps(self._runtime_effective)

    @staticmethod
    def _apply_validator(config: dict[str, Any], validator: Validator | None, source_name: str) -> dict[str, Any]:
        if validator is None:
            return deepcopy(config)

        validated = validator(deepcopy(config))
        return require_object(validated, source_name)
