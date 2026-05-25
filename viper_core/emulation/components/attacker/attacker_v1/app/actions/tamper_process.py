import random

from app.action_implementation import ews, hmi
from app.core.registry import get_host
from app.core.stealth import get_stealth_profile
from app.utils.randomisation import random_subset


HMI_NOISE_ACTIONS = [
    "visit_dashboard",
    "visit_tank_api",
    "visit_login_page",
    "probe_invalid_page",
    "probe_sql_parameters",
    "probe_debug_paths",
]


EWS_NOISE_ACTIONS = [
    "plcctl_list",
    "plcctl_modbus",
    "plcctl_web_dashboard",
    "plcctl_web_monitoring",
    "plcctl_web_programs",
    "plcctl_web_hardware",
    "plcctl_web_settings",
    "explore_filesystem",
    "system_recon",
]


def build_hmi_plan(stealth_level: int) -> list[str]:
    profile = get_stealth_profile(stealth_level)

    plan = random_subset(
        HMI_NOISE_ACTIONS,
        profile["extra_noise_actions_min"],
        profile["extra_noise_actions_max"],
    )

    change_count = random.randint(
        profile["hmi_parameter_changes_min"],
        profile["hmi_parameter_changes_max"],
    )

    plan.extend(["change_parameters"] * change_count)

    random.shuffle(plan)

    return plan


def build_ews_plan(stealth_level: int) -> list[str]:
    profile = get_stealth_profile(stealth_level)

    plan = random_subset(
        EWS_NOISE_ACTIONS,
        profile["extra_noise_actions_min"],
        profile["extra_noise_actions_max"],
    )

    plan.extend([
        "craft_st_on_ews",
        "pseudo_upload",
    ])

    random.shuffle(plan)

    return plan


def execute(
    host_id: str,
    process_id: str,
    stealth_level: int,
) -> dict:
    host = get_host(host_id)

    host_ip = host["ip"]
    host_type = host["type"]
    web_port = host.get("web_port", 80)
    web_credentials = host.get("web_credentials", [])
    plc_id = (
        process_id.removeprefix("process-")
        if process_id.startswith("process-")
        else process_id
    )

    completed_steps = []

    if host_type == "hmi":
        plan = build_hmi_plan(stealth_level)

        for step in plan:
            if step == "change_parameters":
                hmi.change_parameters(
                    host_ip,
                    web_port,
                    plc_id,
                    web_credentials,
                )

            elif step == "visit_dashboard":
                hmi.visit_dashboard(host_ip, web_port, web_credentials)

            elif step == "visit_tank_api":
                hmi.visit_tank_api(host_ip, web_port, web_credentials)

            elif step == "visit_login_page":
                hmi.visit_login_page(host_ip, web_port)

            elif step == "probe_invalid_page":
                hmi.probe_invalid_page(host_ip, web_port)

            elif step == "probe_sql_parameters":
                hmi.probe_sql_parameters(
                    host_ip,
                    web_port,
                    plc_id,
                    web_credentials,
                )

            elif step == "probe_debug_paths":
                hmi.probe_debug_paths(host_ip, web_port)

            completed_steps.append(step)

        return {
            "status": "completed",
            "detail": (
                f"HMI manipulation activity executed against "
                f"{host_id}; process_id={process_id}"
            ),
            "steps": completed_steps,
        }

    if host_type == "ews":
        credential = host["ssh_credentials"][0]
        ssh_port = host.get("ssh_port", 22)

        plan = build_ews_plan(stealth_level)

        for step in plan:
            if step == "craft_st_on_ews":
                ews.craft_st_on_ews(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ssh_port,
                )

            elif step == "pseudo_upload":
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    [
                        "web",
                        plc_id,
                        "pseudo-upload",
                        str(stealth_level),
                    ],
                    ssh_port,
                )

            elif step == "plcctl_list":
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
                    ["modbus", plc_id],
                    ssh_port,
                )

            elif step == "plcctl_web_dashboard":
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", plc_id, "dashboard"],
                    ssh_port,
                )

            elif step == "plcctl_web_monitoring":
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", plc_id, "monitoring"],
                    ssh_port,
                )

            elif step == "plcctl_web_programs":
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", plc_id, "programs"],
                    ssh_port,
                )

            elif step == "plcctl_web_hardware":
                ews.run_remote_plcctl(
                    host_ip,
                    credential["username"],
                    credential["password"],
                    ["web", plc_id, "hardware"],
                    ssh_port,
                )

            elif step == "plcctl_web_settings":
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
            "detail": (
                f"EWS manipulation activity executed against "
                f"{host_id}; process_id={process_id}"
            ),
            "steps": completed_steps,
        }

    return {
        "status": "failed",
        "detail": f"Unsupported host type: {host_type}",
        "steps": [],
    }
