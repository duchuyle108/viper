import time


def execute() -> dict:
    time.sleep(1)
    return {
        "status": "completed",
        "detail": f"Idle completed",
        "steps": ["sleep"],
    }