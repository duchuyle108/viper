from fastapi import FastAPI

from app.api.routes import create_router
from app.config.settings import load_settings
from app.watcher.watcher import Watcher


def create_app() -> FastAPI:
    settings = load_settings()
    watcher = Watcher(settings)

    app = FastAPI(title="ViPER Watcher API", version="1.0.0")
    app.include_router(create_router(watcher))

    return app


app = create_app()