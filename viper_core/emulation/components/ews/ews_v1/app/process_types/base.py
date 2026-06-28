from typing import Any, Protocol


class ProcessHandler(Protocol):
    process_type: str

    def build_plc_inventory(self, process_cfg: dict[str, Any]) -> dict[str, Any]:
        ...
