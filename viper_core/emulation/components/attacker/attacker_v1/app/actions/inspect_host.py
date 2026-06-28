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


def _require_processes(host: dict) -> list[str]:
    processes = [str(item) for item in host.get("processes", []) if str(item)]
    if not processes:
        raise ValueError("host does not define processes")
    return processes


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
    http_port = host.get("http_port", 80)
    http_credentials = host.get("http_credentials", [])


    completed_steps = []

    if host_type == "hmi":
        plan = build_hmi_plan(stealth_level)

        for step in plan:
            if step == "visit_login_page":
                hmi.visit_login_page(host_ip, http_port)

            elif step == "visit_dashboard":
                hmi.visit_dashboard(host_ip, http_port, http_credentials)

            elif step == "visit_tank_api":
                hmi.visit_tank_api(host_ip, http_port, http_credentials)

            elif step == "probe_invalid_page":
                hmi.probe_invalid_page(host_ip, http_port)

            elif step == "probe_sql_login":
                hmi.probe_sql_login(host_ip, http_port)

            elif step == "probe_sql_parameters":
                process_name = random.choice(_require_processes(host))
                hmi.probe_sql_parameters(
                    host_ip,
                    http_port,
                    process_name,
                    http_credentials,
                )

            elif step == "probe_path_traversal":
                hmi.probe_path_traversal(host_ip, http_port)

            elif step == "probe_debug_paths":
                hmi.probe_debug_paths(host_ip, http_port)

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
                process_name = random.choice(_require_processes(host))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", process_name, "dashboard"],
                    ssh_port,
                )

            elif step == "plcctl_web_programs":
                process_name = random.choice(_require_processes(host))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", process_name, "programs"],
                    ssh_port,
                )

            elif step == "plcctl_web_monitoring":
                process_name = random.choice(_require_processes(host))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", process_name, "monitoring"],
                    ssh_port,
                )

            elif step == "plcctl_web_hardware":
                process_name = random.choice(_require_processes(host))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", process_name, "hardware"],
                    ssh_port,
                )

            elif step == "plcctl_web_settings":
                process_name = random.choice(_require_processes(host))
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", process_name, "settings"],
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
