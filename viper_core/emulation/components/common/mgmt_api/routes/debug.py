from fastapi import APIRouter, HTTPException, Query

from ..config import MgmtApiConfig
from ..provider import MgmtProvider
from ..schemas import ExecCommandRequest, ExecCommandResponse


def create_debug_router(provider: MgmtProvider, config: MgmtApiConfig) -> APIRouter:
    router = APIRouter()

    @router.get("/debug/logs")
    def logs(lines: int | None = Query(default=None, ge=1)) -> dict[str, object]:
        line_count = lines if lines is not None else config.default_log_lines
        line_count = min(line_count, config.max_log_lines)
        try:
            return provider.read_logs(config.log_file_path, line_count)
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @router.post("/debug/exec", response_model=ExecCommandResponse)
    def exec_command(payload: ExecCommandRequest) -> ExecCommandResponse:
        if not config.enable_command_exec:
            raise HTTPException(status_code=403, detail="command execution disabled")

        timeout_s = payload.timeout_s or config.default_command_timeout_s
        timeout_s = min(timeout_s, config.max_command_timeout_s)
        try:
            result = provider.execute_command(payload.argv, timeout_s=timeout_s)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        return ExecCommandResponse(
            argv=result.argv,
            returncode=result.returncode,
            timed_out=result.timed_out,
            stdout=result.stdout,
            stderr=result.stderr,
        )

    return router
