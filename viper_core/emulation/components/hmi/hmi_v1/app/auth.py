from fastapi import Request

SESSION_COOKIE_NAME = "viper_hmi_session"
SESSION_VALUE = "authenticated"


def create_session_token(username: str) -> str:
    return SESSION_VALUE


def is_authenticated(request: Request) -> bool:
    return request.cookies.get(SESSION_COOKIE_NAME) == SESSION_VALUE