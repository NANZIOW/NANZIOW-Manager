from pydantic import BaseModel, Field
from typing import Any, Literal

class DeviceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80, pattern=r".*\S.*")

class Heartbeat(BaseModel):
    kodi_version: str = Field(default="", max_length=40)
    addon_version: str = Field(default="", max_length=40)
    platform: str = Field(default="", max_length=80)

class CommandCreate(BaseModel):
    command: str = Field(min_length=1, max_length=40)
    payload: dict[str, Any] = Field(default_factory=dict)

class CommandResult(BaseModel):
    status: Literal["completed", "failed"]
    result: dict[str, Any] = Field(default_factory=dict)
    error: str | None = Field(default=None, max_length=500)
