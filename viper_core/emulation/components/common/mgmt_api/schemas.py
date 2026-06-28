from typing import Any

from pydantic import BaseModel, Field


class UpdateConfigRequest(BaseModel):
    updates: dict[str, Any]


class InterfaceSelectionRequest(BaseModel):
    interfaces: list[str] = Field(min_length=1)

    def normalize_interfaces(self) -> list[str]:
        cleaned = [item for item in self.interfaces if item]
        if len(cleaned) != len(self.interfaces):
            raise ValueError("interface names must be non-empty")
        return list(dict.fromkeys(cleaned))


class SetInterfaceIpRequest(BaseModel):
    interface: str = Field(min_length=1)
    cidr: str = Field(min_length=1)


class ExecCommandRequest(BaseModel):
    argv: list[str] = Field(min_length=1)
    timeout_s: int | None = Field(default=None, ge=1, le=600)


class ExecCommandResponse(BaseModel):
    argv: list[str]
    returncode: int
    timed_out: bool
    stdout: str
    stderr: str


class AgentActRequest(BaseModel):
    action: str = Field(min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)
