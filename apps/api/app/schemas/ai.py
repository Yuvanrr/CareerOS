from typing import Any

from pydantic import BaseModel, Field


class AIModelOut(BaseModel):
    name: str
    size: int | None = None
    modified_at: str | None = None
    digest: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class AIStatusOut(BaseModel):
    provider: str
    enabled: bool
    available: bool
    base_url: str
    default_model: str
    selected_model: str | None = None
    embedding_model: str | None = None
    models: list[AIModelOut] = []
    selected_model_installed: bool | None = None
    prompt_version: str
    cache_size: int = 0
    error: str | None = None


class AICompleteRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=100000)
    system: str | None = None
    model: str | None = None
    json_mode: bool = False
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    timeout_seconds: int | None = Field(default=None, ge=1, le=600)


class AICompleteResponse(BaseModel):
    text: str
    model: str
    provider: str
    prompt_version: str
    cached: bool = False
