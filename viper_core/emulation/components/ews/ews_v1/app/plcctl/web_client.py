import pickle
import re
import signal
from pathlib import Path
from typing import Any

import requests


WEB_PATHS = {
    "dashboard": "/dashboard",
    "programs": "/programs",
    "slaves": "/modbus",
    "monitoring": "/monitoring",
    "hardware": "/hardware",
    "users": "/users",
    "settings": "/settings",
}


class PseudoUploadTimeout(Exception):
    pass


def timeout_handler(signum, frame) -> None:
    raise PseudoUploadTimeout("pseudo_upload timed out")


def cookie_path(plc: dict[str, Any]) -> Path:
    return Path(f"/tmp/openplc_{plc['ip']}.session")


def base_url(plc: dict[str, Any]) -> str:
    return f"http://{plc['ip']}:{int(plc.get('web_port', 8080))}"


def request_timeout(plc: dict[str, Any]) -> int:
    return int(plc.get("web_request_timeout", 10))


def save_session(session: requests.Session, path: Path) -> None:
    with path.open("wb") as file:
        pickle.dump(session.cookies, file)


def load_session(path: Path) -> requests.Session:
    session = requests.Session()

    with path.open("rb") as file:
        session.cookies.update(pickle.load(file))

    return session


def login(plc: dict[str, Any]) -> requests.Session:
    session = requests.Session()

    response = session.post(
        f"{base_url(plc)}/login",
        data={
            "username": plc.get("username", "openplc"),
            "password": plc.get("password", "openplc"),
        },
        timeout=request_timeout(plc),
    )

    response.raise_for_status()

    save_session(session, cookie_path(plc))

    print(f"[*] Logged in to process {plc.get('name', plc['ip'])}")

    return session


def get_or_login(plc: dict[str, Any]) -> requests.Session:
    path = cookie_path(plc)

    if path.exists() and path.stat().st_size > 0:
        return load_session(path)

    return login(plc)


def get_page(plc: dict[str, Any], page: str) -> None:
    if page not in WEB_PATHS:
        valid = ", ".join(sorted(WEB_PATHS))
        raise SystemExit(f"Unknown page: {page}. Valid pages: {valid}")

    session = get_or_login(plc)

    response = session.get(
        f"{base_url(plc)}{WEB_PATHS[page]}",
        timeout=request_timeout(plc),
    )

    response.raise_for_status()

    print(response.text)


def get_st_file(level: str) -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    path = repo_root / "st_files" / f"level_{level}.st"

    if not path.exists():
        raise SystemExit(f"ST file level not found: {path}")

    return path


def make_program_name(prog_file: str, level: str) -> str:
    stem = Path(prog_file).stem
    return f"pseudo_upload_l{level}_{stem}"


def extract_upload_fields(html: str) -> tuple[str, str]:
    prog_file_match = re.search(
        r'<input type=[\'"]hidden[\'"] value=[\'"]([^\'"]+\.st)[\'"] id=[\'"]prog_file[\'"]',
        html,
    )

    epoch_time_match = re.search(
        r'<input type=[\'"]hidden[\'"] value=[\'"](\d+)[\'"] id=[\'"]epoch_time[\'"]',
        html,
    )

    if not prog_file_match:
        raise SystemExit("Could not extract prog_file from upload response")

    if not epoch_time_match:
        raise SystemExit("Could not extract epoch_time from upload response")

    return prog_file_match.group(1), epoch_time_match.group(1)


def find_program_id(
    plc: dict[str, Any],
    session: requests.Session,
    prog_file: str,
) -> str:
    response = session.get(
        f"{base_url(plc)}/programs?list_all=1",
        timeout=request_timeout(plc),
    )

    response.raise_for_status()

    print(response.text)

    pattern = r"reload-program\?table_id=(\d+).*?" + re.escape(prog_file)

    match = re.search(
        pattern,
        response.text,
        re.DOTALL,
    )

    if not match:
        raise SystemExit(f"Could not find table_id for uploaded file: {prog_file}")

    return match.group(1)


def remove_program(
    plc: dict[str, Any],
    session: requests.Session,
    program_id: str,
) -> None:
    response = session.get(
        f"{base_url(plc)}/remove-program?id={program_id}",
        timeout=request_timeout(plc),
    )

    response.raise_for_status()

    print(response.text)


def get_dashboard_html(
    plc: dict[str, Any],
    session: requests.Session,
) -> str:
    response = session.get(
        f"{base_url(plc)}/dashboard",
        timeout=request_timeout(plc),
    )

    response.raise_for_status()

    print(response.text)

    return response.text


def get_plc_status(
    plc: dict[str, Any],
    session: requests.Session,
) -> str:
    html = get_dashboard_html(plc, session)

    if "Running:" in html or "Status: <font color = '#02CC07'>Running</font>" in html:
        return "running"

    if "Stopped:" in html or "Status: <font color = 'Red'>Stopped</font>" in html:
        return "stopped"

    return "unknown"


def start_if_stopped(plc: dict[str, Any]) -> None:
    session = get_or_login(plc)

    status = get_plc_status(plc, session)

    print(f"[*] Process status: {status}")

    if status == "running":
        print("[*] Process already running; no action taken")
        return

    if status != "stopped":
        raise SystemExit("[!] Process status unknown; refusing to call start_plc")

    response = session.get(
        f"{base_url(plc)}/start_plc",
        timeout=request_timeout(plc),
    )

    response.raise_for_status()

    print(response.text)
    print("[*] Start command sent")


def pseudo_upload(plc: dict[str, Any], level: str) -> None:
    timeout_seconds = int(plc.get("pseudo_upload_timeout", 10))

    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(timeout_seconds)

    try:
        path = get_st_file(level)

        session = get_or_login(plc)

        print(f"[*] Using ST file: {path}")
        print("[*] Submitting upload request")

        with path.open("rb") as file:
            response = session.post(
                f"{base_url(plc)}/upload-program",
                files={
                    "file": file,
                },
                data={
                    "submit": "Upload Program",
                },
                timeout=request_timeout(plc),
            )

        response.raise_for_status()

        print(response.text)

        prog_file, epoch_time = extract_upload_fields(response.text)

        print(f"[*] Uploaded temporary file: {prog_file}")
        print(f"[*] Upload epoch time: {epoch_time}")

        program_name = make_program_name(prog_file, level)

        program_description = (
            f"EWS pseudo upload traffic generation test level {level}"
        )

        print(f"[*] Confirming upload as program: {program_name}")

        confirm_response = session.post(
            f"{base_url(plc)}/upload-program-action",
            data={
                "prog_name": program_name,
                "prog_descr": program_description,
                "prog_file": prog_file,
                "epoch_time": epoch_time,
            },
            timeout=request_timeout(plc),
        )

        confirm_response.raise_for_status()

        print(confirm_response.text)

        print("[*] Upload metadata submitted")

        program_id = find_program_id(
            plc=plc,
            session=session,
            prog_file=prog_file,
        )

        print(f"[*] Uploaded program table id: {program_id}")

        remove_program(
            plc=plc,
            session=session,
            program_id=program_id,
        )

        print(f"[*] Removed uploaded program id: {program_id}")

    except PseudoUploadTimeout as exc:
        raise SystemExit(str(exc)) from exc

    finally:
        signal.alarm(0)
