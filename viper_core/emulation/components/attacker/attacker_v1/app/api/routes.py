from fastapi import APIRouter, HTTPException

from app.agent.action_space import build_action_space, choose_random_action
from app.agent.runner import abort_current_action, get_status, start_action
from app.agent.strategy import get_mode, resolve_stealth_level, set_mode
from app.api.schemas import ActRequest, ModeRequest, Status
from app.core.registry import get_hosts

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/hosts")
def hosts():
    return get_hosts()


@router.get("/action-space")
def action_space():
    return {"actions": build_action_space()}


@router.get("/status", response_model=Status)
def status():
    return get_status()


@router.post("/stop", response_model=Status)
def stop():
    return abort_current_action()


@router.get("/mode")
def read_mode():
    return get_mode()


@router.post("/mode")
def update_mode(request: ModeRequest):
    try:
        return set_mode(
            strategy=request.strategy,
            stealth_level=request.stealth_level,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/act", response_model=Status)
def act(request: ActRequest):
    mode = get_mode()

    if mode["strategy"] == "manual":
        if request.action is None:
            raise HTTPException(
                status_code=400,
                detail="action is required in manual mode",
            )

        action_name = request.action
        payload = build_manual_payload(request)

    elif mode["strategy"] == "random":
        selected = choose_random_action()
        action_name = selected["action"]
        payload = selected["payload"]

    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown strategy: {mode['strategy']}",
        )

    payload["stealth_level"] = resolve_stealth_level(
        request.stealth_level,
    )

    validate_action_payload(action_name, payload)

    return _start(action_name, payload)


def build_manual_payload(request: ActRequest) -> dict:
    payload = {}

    if request.host_id is not None:
        payload["host_id"] = request.host_id

    if request.process_id is not None:
        payload["process_id"] = request.process_id

    return payload


def validate_action_payload(action_name: str, payload: dict) -> None:
    valid_actions = {
        "idle",
        "scan_network",
        "scan_host",
        "exploit_host",
        "inspect_host",
        "tamper_process",
    }

    if action_name not in valid_actions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported action: {action_name}",
        )

    if action_name in {
        "scan_host",
        "exploit_host",
        "inspect_host",
    }:
        if "host_id" not in payload:
            raise HTTPException(
                status_code=400,
                detail="host_id is required",
            )

    if action_name in {
        "idle",
        "scan_network",
        "scan_host",
        "exploit_host",
        "inspect_host",
    } and "process_id" in payload:
        raise HTTPException(
            status_code=400,
            detail=f"process_id is not allowed for action: {action_name}",
        )

    if action_name == "tamper_process":
        if "host_id" not in payload:
            raise HTTPException(
                status_code=400,
                detail="host_id is required",
            )

        if "process_id" not in payload:
            raise HTTPException(
                status_code=400,
                detail="process_id is required",
            )


def _start(action_name: str, payload: dict):
    try:
        return start_action(action_name, payload)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
