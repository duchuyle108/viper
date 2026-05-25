from dataclasses import dataclass


ALL_HOSTS = "__all_hosts__"
ALL_PROCESSES = "__all_processes__"


@dataclass(frozen=True)
class DefenderAction:
    target_host: str | None = None
    target_process: str | None = None