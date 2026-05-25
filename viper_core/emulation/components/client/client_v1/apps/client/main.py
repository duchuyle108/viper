from common.logging import log_info
from engine import ClientEngine
from settings import load_config


def main() -> None:
    try:
        config = load_config()
        engine = ClientEngine(config)
        engine.run_forever()
    except Exception as exc:
        log_info(f"status=fatal error={exc}")
        raise


if __name__ == "__main__":
    main()