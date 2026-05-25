import json
import sys
from pathlib import Path

from app.actions import (
    exploit_host,
    idle,
    inspect_host,
    tamper_process,
    scan_host,
    scan_network,
)
from app.action_implementation.cleanup import cleanup_cookies


ACTION_MAP = {
    "idle": idle.execute,
    "scan_network": scan_network.execute,
    "scan_host": scan_host.execute,
    "exploit_host": exploit_host.execute,
    "inspect_host": inspect_host.execute,
    "tamper_process": tamper_process.execute,
}


def main() -> None:
    if len(sys.argv) != 4:
        raise SystemExit(
            "Usage: worker <action> <payload_json> <result_path>"
        )

    action_name = sys.argv[1]
    payload = json.loads(sys.argv[2])
    result_path = Path(sys.argv[3])

    cleanup_error: str | None = None

    try:
        if action_name not in ACTION_MAP:
            result = {
                "status": "failed",
                "detail": f"Unknown action: {action_name}",
                "steps": [],
            }
        else:
            result = ACTION_MAP[action_name](**payload)

    except Exception as exc:
        result = {
            "status": "failed",
            "detail": str(exc),
            "steps": [],
        }

    finally:
        try:
            cleanup_cookies()
        except Exception as exc:
            cleanup_error = str(exc)

    if cleanup_error:
        detail = result.get("detail", "")
        suffix = f" [cleanup_warning: {cleanup_error}]"
        result["detail"] = f"{detail}{suffix}" if detail else suffix.strip()

    result_path.write_text(
        json.dumps(result),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
