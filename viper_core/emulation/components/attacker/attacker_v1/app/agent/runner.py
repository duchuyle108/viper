from app.agent import AttackerAction, get_attacker_agent


def start_action(action_name: str, payload: dict) -> dict:
    action = AttackerAction(
        action_type=action_name,
        target_host=payload.get("host_id"),
        target_process=payload.get("process_id"),
    )
    return get_attacker_agent().start_action(
        action=action,
        requested_stealth_level=payload.get("stealth_level"),
    )


def get_status() -> dict:
    return get_attacker_agent().get_status()


def abort_current_action() -> dict:
    return get_attacker_agent().abort_current_action()
