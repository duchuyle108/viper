import os
import random
import threading
import time

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.auth import create_session_token, is_authenticated
from app.db import init_db, verify_user
from app.modbus_client import load_plcs, read_tank, write_parameters

POLL_INTERVAL_SECONDS = float(os.getenv("POLL_INTERVAL_SECONDS", "1.0"))
LAMBDA_PER_MIN = float(os.getenv("LAMBDA_PER_MIN", "0.0"))

PLC_CACHE: dict[str, dict] = {}
PLC_CACHE_LOCK = threading.Lock()

app = FastAPI(title="ViPER HMI")

app.mount("/static", StaticFiles(directory="app/static"), name="static")

templates = Jinja2Templates(directory="app/templates")


def polling_loop() -> None:
    while True:
        updated_cache = {}

        for plc in load_plcs():
            tank_state = read_tank(plc)
            updated_cache[plc["id"]] = tank_state

        with PLC_CACHE_LOCK:
            PLC_CACHE.clear()
            PLC_CACHE.update(updated_cache)

        time.sleep(POLL_INTERVAL_SECONDS)


def benign_activity_loop() -> None:
    while True:
        if LAMBDA_PER_MIN <= 0:
            time.sleep(5)
            continue

        lambda_per_second = LAMBDA_PER_MIN / 60.0
        wait_time = random.expovariate(lambda_per_second)

        time.sleep(wait_time)

        plcs = load_plcs()

        if not plcs:
            continue

        selected_plcs = random.sample(
            plcs,
            random.randint(1, len(plcs)),
        )

        for plc in selected_plcs:
            try:
                min_level = 30
                max_level = 70

                write_parameters(
                    plc=plc,
                    min_level=min_level,
                    max_level=max_level,
                )

                print(
                    "[BENIGN] "
                    f"plc={plc['id']} "
                    f"min_level={min_level} "
                    f"max_level={max_level}",
                    flush=True,
                )

            except Exception as exc:
                print(
                    "[BENIGN ERROR] "
                    f"plc={plc['id']} "
                    f"error={exc}",
                    flush=True,
                )


@app.on_event("startup")
def startup() -> None:
    init_db()

    polling_thread = threading.Thread(
        target=polling_loop,
        daemon=True,
    )
    polling_thread.start()

    benign_thread = threading.Thread(
        target=benign_activity_loop,
        daemon=True,
    )
    benign_thread.start()


def get_cached_tanks() -> list[dict]:
    with PLC_CACHE_LOCK:
        return list(PLC_CACHE.values())


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    if not is_authenticated(request):
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(
        name="index.html",
        context={
            "request": request,
            "tanks": get_cached_tanks(),
        },
        request=request,
    )


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        name="login.html",
        context={"request": request},
        request=request,
    )


@app.post("/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
):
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


@app.post("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)

    response.delete_cookie(
        key="viper_hmi_session",
        path="/",
    )

    return response


@app.get("/api/tanks")
def api_tanks(request: Request):
    if not is_authenticated(request):
        return {"authenticated": False, "tanks": []}

    return get_cached_tanks()


@app.post("/plcs/{plc_id}/parameters")
def update_parameters(
    request: Request,
    plc_id: str,
    min_level: int = Form(...),
    max_level: int = Form(...),
):
    if not is_authenticated(request):
        return RedirectResponse("/login", status_code=303)

    if min_level < 0 or min_level > 100:
        raise HTTPException(
            status_code=400,
            detail="min_level must be between 0 and 100",
        )

    if max_level < 0 or max_level > 100:
        raise HTTPException(
            status_code=400,
            detail="max_level must be between 0 and 100",
        )

    if min_level >= max_level:
        raise HTTPException(
            status_code=400,
            detail="min_level must be less than max_level",
        )

    plc = next(
        (item for item in load_plcs() if item["id"] == plc_id),
        None,
    )

    if plc is None:
        raise HTTPException(status_code=404, detail="PLC not found")

    write_parameters(
        plc=plc,
        min_level=min_level,
        max_level=max_level,
    )

    return RedirectResponse("/", status_code=303)