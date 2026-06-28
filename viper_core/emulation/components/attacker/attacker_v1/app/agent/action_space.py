from typing import Any


def build_action_space(hosts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = [
        {
            "action_type": "idle",
            "target_host": None,
            "target_process": None,
        },
        {
            "action_type": "scan_network",
            "target_host": None,
            "target_process": None,
        },
    ]

    for host in hosts:
        host_id = str(host["id"])
        actions.extend([
            {
                "action_type": "scan_host",
                "target_host": host_id,
                "target_process": None,
            },
            {
                "action_type": "exploit_host",
                "target_host": host_id,
                "target_process": None,
            },
            {
                "action_type": "inspect_host",
                "target_host": host_id,
                "target_process": None,
            },
        ])

        for process_name in _get_processes(host):
            actions.append(
                {
                    "action_type": "tamper_process",
                    "target_host": host_id,
                    "target_process": process_name,
                }
            )

    return actions


def _get_processes(host: dict[str, Any]) -> list[str]:
    if "processes" in host:
        return [str(item) for item in host["processes"] if str(item)]
    return []
