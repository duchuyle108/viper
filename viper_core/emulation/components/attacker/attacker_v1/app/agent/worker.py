import json
import sys
from pathlib import Path

from app.action_implementation.cleanup import cleanup_cookies
from app.agent import AttackerAction, get_attacker_agent


def main() -> None:
    if len(sys.argv) != 4:
        raise SystemExit(
            "Usage: worker <action_json> <stealth_level> <result_path>"
        )

    action = AttackerAction.from_dict(json.loads(sys.argv[1]))
    stealth_level = int(sys.argv[2])
    result_path = Path(sys.argv[3])

    cleanup_error: str | None = None

    try:
        result = get_attacker_agent().run_action(action=action, stealth_level=stealth_level)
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
