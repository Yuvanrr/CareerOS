from typing import Any

import httpx

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError
from app.plugins.base import AIProviderPlugin, PluginHealth, PluginInfo


class OllamaAIProvider(AIProviderPlugin):
    info = PluginInfo(
        id="ai.ollama",
        name="Ollama Local LLM",
        version="1.0.0",
        plugin_type="ai_provider",
        capabilities=["chat", "models", "health"],
        config_schema={
            "type": "object",
            "properties": {
                "base_url": {"type": "string"},
                "model": {"type": "string"},
                "timeout_seconds": {"type": "integer"},
            },
        },
    )

    def _settings(self, config: dict[str, Any] | None = None) -> tuple[str, str, int]:
        settings = get_settings()
        cfg = config or {}
        base_url = str(cfg.get("base_url") or settings.ollama_base_url).rstrip("/")
        model = str(cfg.get("model") or settings.ollama_model)
        timeout = int(cfg.get("timeout_seconds") or settings.ollama_timeout_seconds)
        return base_url, model, timeout

    def health(self, config: dict[str, Any] | None = None) -> PluginHealth:
        settings = get_settings()
        if not settings.ollama_enabled:
            return PluginHealth(status="unavailable", error="Ollama is disabled", details={"enabled": False})
        base_url, model, timeout = self._settings(config)
        try:
            with httpx.Client(timeout=min(timeout, 10)) as client:
                response = client.get(f"{base_url}/api/tags")
                response.raise_for_status()
            models = [item.get("name") for item in response.json().get("models", [])]
            return PluginHealth(status="healthy", details={"base_url": base_url, "model": model, "available_models": models})
        except Exception as exc:
            return PluginHealth(status="unavailable", error=str(exc), details={"base_url": base_url, "model": model})

    def execute(self, payload: dict[str, Any] | None = None) -> Any:
        payload = payload or {}
        return self.complete(
            payload.get("prompt", ""),
            system=payload.get("system"),
            model=payload.get("model"),
            json_mode=bool(payload.get("json_mode", False)),
            temperature=float(payload.get("temperature", 0.2)),
            timeout_seconds=payload.get("timeout_seconds"),
            config=payload.get("config"),
        )

    def list_models(self, config: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        base_url, _, timeout = self._settings(config)
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.get(f"{base_url}/api/tags")
                response.raise_for_status()
            return response.json().get("models", [])
        except httpx.HTTPError as exc:
            raise ExternalServiceError(f"Could not reach Ollama: {exc}") from exc

    def complete(
        self,
        prompt: str,
        *,
        system: str | None = None,
        model: str | None = None,
        json_mode: bool = False,
        temperature: float = 0.2,
        timeout_seconds: int | None = None,
        config: dict[str, Any] | None = None,
    ) -> str:
        base_url, default_model, default_timeout = self._settings(config)
        selected_model = model or default_model
        timeout = timeout_seconds or default_timeout
        payload: dict[str, Any] = {
            "model": selected_model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if system:
            payload["system"] = system
        if json_mode:
            payload["format"] = "json"
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.post(f"{base_url}/api/generate", json=payload)
                response.raise_for_status()
            data = response.json()
            return str(data.get("response", ""))
        except httpx.HTTPError as exc:
            raise ExternalServiceError(f"Ollama inference failed: {exc}") from exc
