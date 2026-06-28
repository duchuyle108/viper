from collections.abc import Mapping
from typing import Any, Protocol


class ProcessHandler(Protocol):
    process_type: str
    template_name: str
    css_files: list[str]
    js_files: list[str]

    def read_state(self, process_cfg: dict[str, Any]) -> dict[str, Any]:
        ...

    def parse_control_form(self, form_data: Mapping[str, Any]) -> dict[str, Any]:
        ...

    def write_controls(self, process_cfg: dict[str, Any], controls: dict[str, Any]) -> None:
        ...
