import random

from adapters.ssh import run_ssh_command
from common.logging import log_action
from models import ActionResult, Host
from selection import choose_weighted_action


EWS_ACTIONS = [
    ("web_dashboard", 25),
    ("web_programs", 10),
    ("web_slaves", 8),
    ("web_monitoring", 15),
    ("web_hardware", 7),
    ("web_users", 5),
    ("web_settings", 5),
    ("modbus_check_online", 8),
    ("modbus_all", 15),
    ("modbus_hr", 4),
    ("modbus_ir", 3),
    ("modbus_coil", 2),
    ("modbus_discrete", 1),
    ("web_pseudo_upload_start", 5),
]


UPLOAD_LEVELS = [
    ("1", 60),
    ("2", 30),
    ("3", 10),
    ("4", 0),
    ("5", 0),
]


def run_ews_behaviour(
    host: Host,
    min_actions: int,
    max_actions: int,
    client_id: str,
    turn: int,
) -> ActionResult:
    username = host.username or "engineer"
    password = host.password or "engineer"
    port = host.ports.get("ssh", 22)

    action_count = random.randint(min_actions, max_actions)
    selected_actions = _select_actions(action_count)

    executed = []
    failed = []

    for action in selected_actions:
        plc_index = random.randint(0, host.plc_count - 1)
        command = _build_command(action, plc_index)

        action_ok, action_detail = run_ssh_command(
            host.ip,
            port=port,
            username=username,
            password=password,
            command=command,
        )

        log_action(
            client_id=client_id,
            turn=turn,
            target_id=host.id,
            target_type=host.type,
            action=f"{action}:plc={plc_index}",
            ok=action_ok,
            detail=action_detail,
        )

        if action_ok:
            executed.append(f"{action}:plc={plc_index}")
        else:
            failed.append(f"{action}:plc={plc_index}:{action_detail}")

    return ActionResult(
        action="ews_turn",
        target_id=host.id,
        target_type=host.type,
        ok=len(failed) == 0,
        detail=f"ok={len(executed)} fail={len(failed)} actions={','.join(executed)}",
    )


def _select_actions(action_count: int) -> list[str]:
    selected = []
    pseudo_upload_used = False

    while len(selected) < action_count:
        action = choose_weighted_action(EWS_ACTIONS)

        if action == "web_pseudo_upload_start":
            if pseudo_upload_used:
                continue
            pseudo_upload_used = True

        selected.append(action)

    return selected


def _build_command(action: str, plc_index: int) -> str:
    if action == "web_dashboard":
        return f"plcctl web {plc_index} dashboard"

    if action == "web_programs":
        return f"plcctl web {plc_index} programs"

    if action == "web_slaves":
        return f"plcctl web {plc_index} slaves"

    if action == "web_monitoring":
        return f"plcctl web {plc_index} monitoring"

    if action == "web_hardware":
        return f"plcctl web {plc_index} hardware"

    if action == "web_users":
        return f"plcctl web {plc_index} users"

    if action == "web_settings":
        return f"plcctl web {plc_index} settings"

    if action == "web_pseudo_upload_start":
        level = choose_weighted_action(UPLOAD_LEVELS)
        return (
            f"plcctl web {plc_index} pseudo-upload {level} && "
            f"plcctl web {plc_index} start-if-stopped"
        )

    if action == "modbus_check_online":
        return f"plcctl modbus {plc_index}"

    if action == "modbus_all":
        return f"plcctl modbus {plc_index} all"

    if action == "modbus_hr":
        return f"plcctl modbus {plc_index} hr"

    if action == "modbus_ir":
        return f"plcctl modbus {plc_index} ir"

    if action == "modbus_coil":
        return f"plcctl modbus {plc_index} coil"

    if action == "modbus_discrete":
        return f"plcctl modbus {plc_index} discrete"

    return f"plcctl web {plc_index} dashboard"