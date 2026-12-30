from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PluginOut(BaseModel):
    id: str
    name: str
    version: str
    plugin_type: str
    capabilities: list[str] = Field(default_factory=list)
    enabled: bool = True
    health_status: str = "unknown"
    last_error: str | None = None
    last_checked_at: datetime | None = None
    config_schema: dict[str, Any] = Field(default_factory=dict)


class PluginConfigIn(BaseModel):
    enabled: bool | None = None
    config: dict[str, Any] = Field(default_factory=dict)


class PluginConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plugin_id: str
    enabled: bool
    config: dict[str, Any]
    health_status: str
    last_error: str | None = None
    last_checked_at: datetime | None = None
