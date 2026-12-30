from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class PreferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
    value: dict[str, Any]
    updated_at: datetime


class PreferenceIn(BaseModel):
    value: dict[str, Any]


class SettingsOut(BaseModel):
    ai: dict[str, Any]
    storage: dict[str, Any]
    preferences: dict[str, Any]


class DataExportOut(BaseModel):
    exported_at: datetime
    profile: Any | None = None
    resumes: list[Any] = []
    jobs: list[Any] = []
    applications: list[Any] = []
    companies: list[Any] = []
    preferences: dict[str, Any] = {}
