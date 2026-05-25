from datetime import datetime, timezone


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log_info(message: str) -> None:
    print(f"{utc_timestamp()} {message}", flush=True)


def log_turn_start(
    client_id: str,
    turn: int,
    sleep_seconds: float,
    target_id: str,
    target_type: str,
) -> None:
    print(
        f"{utc_timestamp()} client={client_id} turn={turn} "
        f"sleep={sleep_seconds:.2f}s target={target_id} type={target_type} "
        f"event=turn_start",
        flush=True,
    )


def log_action(
    client_id: str,
    turn: int,
    target_id: str,
    target_type: str,
    action: str,
    ok: bool,
    detail: str = "",
) -> None:
    result = "ok" if ok else "fail"

    print(
        f"{utc_timestamp()} client={client_id} turn={turn} "
        f"target={target_id} type={target_type} action={action} "
        f"result={result} detail={detail}",
        flush=True,
    )


def log_turn_end(
    client_id: str,
    turn: int,
    target_id: str,
    target_type: str,
    ok: bool,
    detail: str,
) -> None:
    result = "ok" if ok else "fail"

    print(
        f"{utc_timestamp()} client={client_id} turn={turn} "
        f"target={target_id} type={target_type} event=turn_end "
        f"result={result} detail={detail}",
        flush=True,
    )