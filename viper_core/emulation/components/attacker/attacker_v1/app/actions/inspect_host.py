import random

from app.action_implementation import ews, hmi
from app.core.registry import get_host
from app.core.stealth import get_stealth_profile
from app.utils.randomisation import random_sequence


HMI_INSPECT_ACTIONS = [
    "visit_login_page",
    "visit_dashboard",
    "visit_tank_api",
    "probe_invalid_page",
    "probe_sql_login",
    "probe_sql_parameters",
    "probe_path_traversal",
    "probe_debug_paths",
]


EWS_INSPECT_ACTIONS = [
    "plcctl_list",
    "plcctl_modbus",
    "plcctl_web_dashboard",
    "plcctl_web_programs",
    "plcctl_web_monitoring",
    "plcctl_web_hardware",
    "plcctl_web_settings",
    "explore_filesystem",
    "system_recon",
]


def build_hmi_plan(stealth_level: int) -> list[str]:
    profile = get_stealth_profile(stealth_level)

    return random_sequence(
        HMI_INSPECT_ACTIONS,
        profile["extra_noise_actions_min"],
        profile["extra_noise_actions_max"],
    )


def build_ews_plan(stealth_level: int) -> list[str]:
    profile = get_stealth_profile(stealth_level)

    return random_sequence(
        EWS_INSPECT_ACTIONS,
        profile["extra_noise_actions_min"],
        profile["extra_noise_actions_max"],
    )


def execute(host_id: str, stealth_level: int) -> dict:
    host = get_host(host_id)

    host_ip = host["ip"]
    host_type = host["type"]
    web_port = host.get("web_port", 80)
    web_credentials = host.get("web_credentials", [])


    completed_steps = []

    if host_type == "hmi":
        plan = build_hmi_plan(stealth_level)

        for step in plan:
            if step == "visit_login_page":
                hmi.visit_login_page(host_ip, web_port)

            elif step == "visit_dashboard":
                hmi.visit_dashboard(host_ip, web_port, web_credentials)

            elif step == "visit_tank_api":
                hmi.visit_tank_api(host_ip, web_port, web_credentials)

            elif step == "probe_invalid_page":
                hmi.probe_invalid_page(host_ip, web_port)

            elif step == "probe_sql_login":
                hmi.probe_sql_login(host_ip, web_port)

            elif step == "probe_sql_parameters":
                plc_id = random.choice(host.get("plc_ids", ["0", "1"]))
                hmi.probe_sql_parameters(
                    host_ip,
                    web_port,
                    plc_id,
                    web_credentials,
                )

            elif step == "probe_path_traversal":
                hmi.probe_path_traversal(host_ip, web_port)

            elif step == "probe_debug_paths":
                hmi.probe_debug_paths(host_ip, web_port)

            completed_steps.append(step)

        return {
            "status": "completed",
            "detail": f"HMI learning activity executed against {host_id}",
            "steps": completed_steps,
        }

    if host_type == "ews":
        credential = host["ssh_credentials"][0]
        ssh_port = host.get("ssh_port", 22)

        plan = build_ews_plan(stealth_level)

        for step in plan:
            if step == "plcctl_list":
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["list"],
                    ssh_port,
                )

            elif step == "plcctl_modbus":
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["modbus"],
                    ssh_port,
                )

            elif step == "plcctl_web_dashboard":
                plc_id = random.choice(host.get("plc_ids", ["0", "1"]))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", plc_id, "dashboard"],
                    ssh_port,
                )

            elif step == "plcctl_web_programs":
                plc_id = random.choice(host.get("plc_ids", ["0", "1"]))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", plc_id, "programs"],
                    ssh_port,
                )

            elif step == "plcctl_web_monitoring":
                plc_id = random.choice(host.get("plc_ids", ["0", "1"]))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", plc_id, "monitoring"],
                    ssh_port,
                )

            elif step == "plcctl_web_hardware":
                plc_id = random.choice(host.get("plc_ids", ["0", "1"]))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", plc_id, "hardware"],
                    ssh_port,
                )

            elif step == "plcctl_web_settings":
                plc_id = random.choice(host.get("plc_ids", ["0", "1"]))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", plc_id, "settings"],
                    ssh_port,
                )

            elif step == "explore_filesystem":
                ews.explore_filesystem(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ssh_port,
                )

            elif step == "system_recon":
                ews.system_recon(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ssh_port,
                )

            completed_steps.append(step)

        return {
            "status": "completed",
            "detail": f"EWS learning activity executed against {host_id}",
            "steps": completed_steps,
        }

    return {
        "status": "failed",
        "detail": f"Unsupported host type: {host_type}",
        "steps": [],
    }
