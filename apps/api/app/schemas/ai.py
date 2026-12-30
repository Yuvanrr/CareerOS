from pydantic import BaseModel


class AIModelOut(BaseModel):
    name: str
    size: int | None = None
    modified_at: str | None = None
    digest: str | None = None


class AIStatusOut(BaseModel):
    provider: str
    enabled: bool
    available: bool
    base_url: str
    default_model: str
    selected_model: str | None = None
    models: list[AIModelOut] = []
    error: str | None = None


class AICompleteRequest(BaseModel):
    prompt: str
    system: str | None = None
    model: str | None = None
    json_mode: bool = False
    temperature: float = 0.2
    timeout_seconds: int | None = None


class AICompleteResponse(BaseModel):
    text: str
    model: str
    provider: str
    prompt_version: str
    cached: bool = False
