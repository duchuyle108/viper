import random
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

from common.logging import log_action
from models import ActionResult, Host
from selection import choose_weighted_action


HMI_ACTIONS = [
    ("dashboard", 70),
    ("update_parameters", 30),
]


def run_hmi_behaviour(
    host: Host,
    min_actions: int,
    max_actions: int,
    client_id: str,
    turn: int,
) -> ActionResult:
    client = HmiSession(host)

    login_ok, login_detail = client.login()

    log_action(
        client_id=client_id,
        turn=turn,
        target_id=host.id,
        target_type=host.type,
        action="login",
        ok=login_ok,
        detail=login_detail,
    )

    if not login_ok:
        return ActionResult(
            action="hmi_turn",
            target_id=host.id,
            target_type=host.type,
            ok=False,
            detail=f"login:{login_detail}",
        )

    action_count = random.randint(min_actions, max_actions)
    executed = []
    failed = []

    for _ in range(action_count):
        action = choose_weighted_action(HMI_ACTIONS)
        action_ok, action_detail = _run_action(client, action)

        log_action(
            client_id=client_id,
            turn=turn,
            target_id=host.id,
            target_type=host.type,
            action=action,
            ok=action_ok,
            detail=action_detail,
        )

        if action_ok:
            executed.append(action)
        else:
            failed.append(f"{action}:{action_detail}")

    logout_ok, logout_detail = client.logout()

    log_action(
        client_id=client_id,
        turn=turn,
        target_id=host.id,
        target_type=host.type,
        action="logout",
        ok=logout_ok,
        detail=logout_detail,
    )

    if not logout_ok:
        failed.append(f"logout:{logout_detail}")

    return ActionResult(
        action="hmi_turn",
        target_id=host.id,
        target_type=host.type,
        ok=len(failed) == 0,
        detail=f"ok={len(executed)} fail={len(failed)} actions={','.join(executed)}",
    )


class HmiSession:
    def __init__(self, host: Host) -> None:
        self.host = host
        self.ip = host.ip
        self.port = host.ports.get("http", 80)
        self.base_url = f"http://{self.ip}:{self.port}"
        self.cookie_jar = CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookie_jar)
        )

    def login(self) -> tuple[bool, str]:
        username = self.host.username or "operator"
        password = self.host.password or "operator"

        page_ok, page_detail = self.get("/login")
        if not page_ok:
            return False, f"login_page:{page_detail}"

        return self.post_form(
            "/login",
            {
                "username": username,
                "password": password,
            },
        )

    def logout(self) -> tuple[bool, str]:
        return self.post_form("/logout", {})

    def get(self, path: str, timeout_seconds: int = 10) -> tuple[bool, str]:
        request = urllib.request.Request(
            url=f"{self.base_url}{path}",
            method="GET",
            headers={"User-Agent": "Mozilla/5.0 ViperClient/1.0"},
        )
        return self._send(request, timeout_seconds)

    def post_form(
        self,
        path: str,
        form_data: dict[str, str],
        timeout_seconds: int = 10,
    ) -> tuple[bool, str]:
        encoded = urllib.parse.urlencode(form_data).encode()

        request = urllib.request.Request(
            url=f"{self.base_url}{path}",
            data=encoded,
            method="POST",
            headers={
                "User-Agent": "Mozilla/5.0 ViperClient/1.0",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        return self._send(request, timeout_seconds)

    def _send(
        self,
        request: urllib.request.Request,
        timeout_seconds: int,
    ) -> tuple[bool, str]:
        try:
            with self.opener.open(request, timeout=timeout_seconds) as response:
                status = response.status
        except urllib.error.HTTPError as exc:
            return False, f"http={exc.code}"
        except urllib.error.URLError as exc:
            return False, str(exc.reason)[:120]

        if 200 <= status < 400:
            return True, f"http={status}"

        return False, f"http={status}"


def _run_action(client: HmiSession, action: str) -> tuple[bool, str]:
    if action == "dashboard":
        return client.get("/")

    if action == "update_parameters":
        return _update_parameters(client)

    return False, "unknown action"


def _update_parameters(client: HmiSession) -> tuple[bool, str]:
    plc_id = random.randint(0, client.host.plc_count - 1)
    min_level = 30
    max_level = 70

    return client.post_form(
        f"/plcs/{plc_id}/parameters",
        {
            "min_level": str(min_level),
            "max_level": str(max_level),
        },
    )