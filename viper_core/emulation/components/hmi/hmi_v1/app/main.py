import threading
import time

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.background_activities import background_activity_loop, polling_loop
from app.core.auth import create_session_token, is_authenticated
from app.core.config import (
    get_poll_interval_seconds,
    get_web_host,
    get_web_port,
)
from app.core.db import init_db, verify_user
from app.core.runtime_context import component_name, logger, mgmt_config
from app.mgmt_api import HmiMgmtProvider
from app.services.process_service import (
    get_current_processes,
    get_process_assets,
    get_process_by_name,
    load_processes,
    parse_process_controls,
    write_process_controls,
)
from common.mgmt_api import create_mgmt_api

web_app = FastAPI(title="ViPER HMI Web")
mgmt_api_app = create_mgmt_api(
    provider=HmiMgmtProvider(process_snapshot_fn=lambda: get_current_processes()),
    config=mgmt_config,
)

web_app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


@web_app.on_event("startup")
def startup() -> None:
    init_db()

    polling_thread = threading.Thread(target=polling_loop, daemon=True, name="hmi-polling")
    polling_thread.start()

    background_thread = threading.Thread(
        target=background_activity_loop,
        args=(logger,),
        daemon=True,
        name="hmi-background-activity",
    )
    background_thread.start()


@web_app.get("/", response_class=HTMLResponse)
def index(request: Request):
    if not is_authenticated(request):
        return RedirectResponse("/login", status_code=303)

    process_configs = load_processes()
    process_assets = get_process_assets(process_configs)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "request": request,
            "processes": get_current_processes(),
            "process_css_files": process_assets["css_files"],
            "process_js_files": process_assets["js_files"],
            "refresh_interval_ms": int(get_poll_interval_seconds() * 1000),
        },
    )


@web_app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        request,
        "login.html",
        {"request": request},
    )


@web_app.post("/login")
async def login(
    request: Request,
):
    form_data = await request.form()
    username = str(form_data.get("username", ""))
    password = str(form_data.get("password", ""))
    if not verify_user(username, password):
        raise HTTPException(status_code=401, detail="Invalid login")

    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        key="viper_hmi_session",
        value=create_session_token(username),
        httponly=True,
        samesite="lax",
        path="/",
        max_age=3600,
    )
    return response


@web_app.post("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(key="viper_hmi_session", path="/")
    return response


@web_app.get("/api/processes")
def api_processes(request: Request):
    if not is_authenticated(request):
        return []

    return get_current_processes()


@web_app.post("/processes/{process_name}/parameters")
async def update_parameters(
    request: Request,
    process_name: str,
):
    if not is_authenticated(request):
        return RedirectResponse("/login", status_code=303)

    process_cfg = get_process_by_name(process_name)
    if process_cfg is None:
        raise HTTPException(status_code=404, detail="Process not found")

    form_data = await request.form()
    try:
        controls = parse_process_controls(process_cfg, form_data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    write_process_controls(process_cfg, controls)
    return RedirectResponse("/", status_code=303)


def _run_server(app: FastAPI, host: str, port: int, name: str) -> threading.Thread:
    def _serve() -> None:
        uvicorn.run(app, host=host, port=port, log_level="info")

    thread = threading.Thread(target=_serve, daemon=True, name=name)
    thread.start()
    return thread


def main() -> None:
    logger.info(
        "starting_hmi component=%s web_host=%s web_port=%s mgmt_host=%s mgmt_port=%s",
        component_name,
        get_web_host(),
        get_web_port(),
        mgmt_config.host,
        mgmt_config.port,
    )
    _run_server(web_app, host=get_web_host(), port=get_web_port(), name="hmi-web")
    _run_server(mgmt_api_app, host=mgmt_config.host, port=mgmt_config.port, name="hmi-mgmt-api")

    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
