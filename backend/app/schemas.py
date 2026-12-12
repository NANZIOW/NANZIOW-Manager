from pydantic import BaseModel, Field
from typing import Any

class DeviceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)

class Heartbeat(BaseModel):
    kodi_version: str = Field(default="", max_length=40)
    addon_version: str = Field(default="", max_length=40)
    platform: str = Field(default="", max_length=80)

class CommandCreate(BaseModel):
    command: str
    payload: dict[str, Any] = Field(default_factory=dict)

class CommandResult(BaseModel):
    status: str
    result: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
