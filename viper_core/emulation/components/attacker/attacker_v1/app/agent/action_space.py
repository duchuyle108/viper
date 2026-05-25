import random

from app.core.registry import get_hosts


def as_process_id(value: object) -> str:
    raw = str(value)
    if raw.startswith("process-"):
        return raw
    return f"process-{raw}"


def build_action_space() -> list[dict]:
    actions = [
        {
            "action": "idle",
            "payload": {},
        },
        {
            "action": "scan_network",
            "payload": {
                "host_id": "all",
            },
        },
    ]

    for host in get_hosts():
        host_id = host["id"]

        actions.append({
            "action": "scan_host",
            "payload": {
                "host_id": host_id,
            },
        })

        actions.append({
            "action": "exploit_host",
            "payload": {
                "host_id": host_id,
            },
        })

        actions.append({
            "action": "inspect_host",
            "payload": {
                "host_id": host_id,
            },
        })

        for process_id in get_process_ids(host):
            actions.append({
                "action": "tamper_process",
                "payload": {
                    "host_id": host_id,
                    "process_id": process_id,
                },
            })

    return actions


def choose_random_action() -> dict:
    action_space = build_action_space()

    if not action_space:
        return {
            "action": "idle",
            "payload": {},
        }

    return random.choice(action_space)


def get_process_ids(host: dict) -> list[str]:
    if "plc_ids" in host:
        return [as_process_id(item) for item in host["plc_ids"]]

    if "plc_count" in host:
        return [
            as_process_id(index)
            for index in range(int(host["plc_count"]))
        ]

    if "target_plc_id" in host:
        return [as_process_id(host["target_plc_id"])]

    return ["process-0"]
