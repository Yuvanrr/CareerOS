import hashlib
import json
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError, ValidationError
from app.models import AIAnalysis
from app.plugins import get_registry
from app.plugins.ai.ollama import OllamaAIProvider
from app.repositories import SettingsRepository
from app.schemas.ai import AICompleteRequest, AICompleteResponse, AIModelOut, AIStatusOut

_cache: dict[str, str] = {}


def _plugin() -> OllamaAIProvider:
    plugin = get_registry().require("ai.ollama")
    if not isinstance(plugin, OllamaAIProvider):
        raise ExternalServiceError("Configured AI provider is unavailable")
    return plugin


def _config(db: Session) -> tuple[bool, dict[str, Any], str | None]:
    settings = get_settings()
    repo = SettingsRepository(db)
    row = repo.get_plugin_config("ai.ollama")
    enabled = row.enabled if row else settings.ollama_enabled
    config = dict(row.config or {}) if row else {}
    model = config.get("model") or settings.ollama_model
    return enabled, config, model


def status(db: Session) -> AIStatusOut:
    settings = get_settings()
    enabled, config, selected_model = _config(db)
    plugin = _plugin()
    health = plugin.health(config)
    models = []
    if health.status == "healthy":
        try:
            models = [AIModelOut.model_validate(item) for item in plugin.list_models(config)]
        except Exception:
            models = []
    return AIStatusOut(
        provider="ollama",
        enabled=enabled,
        available=health.status == "healthy",
        base_url=str(config.get("base_url") or settings.ollama_base_url),
        default_model=settings.ollama_model,
        selected_model=selected_model,
        models=models,
        error=health.error,
    )


def models(db: Session) -> list[AIModelOut]:
    enabled, config, _ = _config(db)
    if not enabled:
        raise ExternalServiceError("AI provider is disabled")
    return [AIModelOut.model_validate(item) for item in _plugin().list_models(config)]


def complete(db: Session, request: AICompleteRequest, *, analysis_type: str | None = None, subject_type: str | None = None, subject_id: int | None = None) -> AICompleteResponse:
    settings = get_settings()
    enabled, config, default_model = _config(db)
    if not enabled:
        raise ExternalServiceError("AI provider is disabled")
    model = request.model or default_model
    cache_key = hashlib.sha256(json.dumps({
        "prompt": request.prompt,
        "system": request.system,
        "model": model,
        "json_mode": request.json_mode,
        "temperature": request.temperature,
    }, sort_keys=True).encode()).hexdigest()
    if cache_key in _cache:
        return AICompleteResponse(text=_cache[cache_key], model=model, provider="ollama", prompt_version=settings.ai_prompt_version, cached=True)
    try:
        text = _plugin().complete(
            request.prompt,
            system=request.system,
            model=model,
            json_mode=request.json_mode,
            temperature=request.temperature,
            timeout_seconds=request.timeout_seconds,
            config=config,
        )
    except ExternalServiceError as exc:
        if analysis_type:
            db.add(AIAnalysis(analysis_type=analysis_type, subject_type=subject_type, subject_id=subject_id, model=model, prompt_version=settings.ai_prompt_version, status="error", error=str(exc)))
            db.commit()
        raise
    _cache[cache_key] = text
    if analysis_type:
        db.add(AIAnalysis(analysis_type=analysis_type, subject_type=subject_type, subject_id=subject_id, model=model, prompt_version=settings.ai_prompt_version, input_hash=cache_key, output={"text": text[:10000]}, status="completed"))
        db.commit()
    return AICompleteResponse(text=text, model=model, provider="ollama", prompt_version=settings.ai_prompt_version, cached=False)


def summarize_text(db: Session, text: str, instruction: str, *, max_chars: int = 12000) -> str | None:
    try:
        response = complete(
            db,
            AICompleteRequest(
                prompt=f"{instruction}\n\nContent:\n{text[:max_chars]}",
                system="You are CareerOS, a local-first career assistant. Do not invent facts. Return concise plain text.",
                json_mode=False,
                temperature=0.2,
                timeout_seconds=45,
            ),
        )
        return response.text.strip() or None
    except Exception:
        return None
