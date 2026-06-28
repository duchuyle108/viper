import time

from fastapi import APIRouter, FastAPI, Request

from .config import MgmtApiConfig
from .provider import MgmtProvider


def create_mgmt_router(
    provider: MgmtProvider,
    config: MgmtApiConfig | None = None,
) -> APIRouter:
    cfg = config or MgmtApiConfig.from_env()
    router = APIRouter()

    router.include_router(provider.build_info_router())
    router.include_router(provider.build_config_router())
    router.include_router(provider.build_network_router())
    router.include_router(provider.build_control_router())
    router.include_router(provider.build_debug_router(cfg))

    agent_router = provider.build_agent_router()
    if agent_router is not None:
        router.include_router(agent_router)

    return router


def create_mgmt_api(
    provider: MgmtProvider,
    config: MgmtApiConfig | None = None,
    extension_router: APIRouter | None = None,
) -> FastAPI:
    cfg = config or MgmtApiConfig.from_env()
    app = FastAPI(
        title=f"{provider.component_name} Management API",
        version=provider.component_version,
    )

    @app.middleware("http")
    async def log_mgmt_api_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        client_host = request.client.host if request.client is not None else "-"
        provider.logger.info(
            "mgmt_api request method=%s path=%s status=%s duration_ms=%s client=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            client_host,
        )
        return response

    app.include_router(create_mgmt_router(provider=provider, config=cfg))

    if extension_router is not None:
        app.include_router(extension_router)

    return app
