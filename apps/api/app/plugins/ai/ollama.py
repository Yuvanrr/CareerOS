from typing import Any

import httpx

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError
from app.plugins.base import AIProviderPlugin, PluginHealth, PluginInfo


class OllamaAIProvider(AIProviderPlugin):
    info = PluginInfo(
        id="ai.ollama",
        name="Ollama Local LLM",
        version="1.1.0",
        plugin_type="ai_provider",
        capabilities=["chat", "generate", "embeddings", "models", "health", "structured_output"],
        config_schema={
            "type": "object",
            "properties": {
                "base_url": {"type": "string"},
                "model": {"type": "string"},
                "embedding_model": {"type": "string"},
                "timeout_seconds": {"type": "integer"},
                "temperature": {"type": "number"},
                "num_ctx": {"type": "integer"},
                "num_predict": {"type": "integer"},
            },
        },
    )

    @staticmethod
    def _value(config: dict[str, Any], key: str, default: Any) -> Any:
        value = config.get(key)
        return default if value is None or value == "" else value

    def _config(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        settings = get_settings()
        cfg = config or {}
        return {
            "base_url": str(self._value(cfg, "base_url", settings.ollama_base_url)).rstrip("/"),
            "model": str(self._value(cfg, "model", settings.ollama_model) or ""),
            "embedding_model": str(self._value(cfg, "embedding_model", settings.ollama_embedding_model) or ""),
            "timeout_seconds": int(self._value(cfg, "timeout_seconds", settings.ollama_timeout_seconds)),
            "temperature": float(self._value(cfg, "temperature", settings.ollama_temperature)),
            "num_ctx": int(self._value(cfg, "num_ctx", settings.ollama_num_ctx) or 0),
            "num_predict": int(self._value(cfg, "num_predict", settings.ollama_num_predict) or 0),
        }

    def _client(self, cfg: dict[str, Any], *, timeout: float | None = None) -> httpx.Client:
        return httpx.Client(timeout=timeout or cfg["timeout_seconds"])

    def health(self, config: dict[str, Any] | None = None) -> PluginHealth:
        settings = get_settings()
        if not settings.ollama_enabled:
            return PluginHealth(status="unavailable", error="Ollama is disabled", details={"enabled": False})
        cfg = self._config(config)
        try:
            with self._client(cfg, timeout=min(cfg["timeout_seconds"], 10)) as client:
                version_response = client.get(f"{cfg['base_url']}/api/version")
                version_response.raise_for_status()
                version = version_response.json().get("version")
                tags_response = client.get(f"{cfg['base_url']}/api/tags")
                tags_response.raise_for_status()
                models = tags_response.json().get("models", [])
            model_names = [str(item.get("name") or item.get("model") or "") for item in models]
            model_names = [name for name in model_names if name]
            selected = cfg["model"]
            selected_installed = not selected or selected in model_names or any(name == selected or name.startswith(f"{selected}:") for name in model_names)
            return PluginHealth(
                status="healthy",
                details={
                    "base_url": cfg["base_url"],
                    "version": version,
                    "model": selected,
                    "embedding_model": cfg["embedding_model"],
                    "available_models": model_names,
                    "selected_model_installed": selected_installed,
                },
            )
        except Exception as exc:
            return PluginHealth(status="unavailable", error=str(exc), details={"base_url": cfg["base_url"], "model": cfg["model"]})

    def execute(self, payload: dict[str, Any] | None = None) -> Any:
        payload = payload or {}
        return self.complete(
            payload.get("prompt", ""),
            system=payload.get("system"),
            model=payload.get("model"),
            json_mode=bool(payload.get("json_mode", False)),
            temperature=float(payload.get("temperature", self._config(payload.get("config"))["temperature"])),
            timeout_seconds=payload.get("timeout_seconds"),
            config=payload.get("config"),
        )

    def list_models(self, config: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        cfg = self._config(config)
        try:
            with self._client(cfg) as client:
                response = client.get(f"{cfg['base_url']}/api/tags")
                response.raise_for_status()
            items = []
            for item in response.json().get("models", []):
                name = item.get("name") or item.get("model")
                if not name:
                    continue
                items.append(
                    {
                        "name": str(name),
                        "size": item.get("size"),
                        "modified_at": item.get("modified_at"),
                        "digest": item.get("digest"),
                        "details": item.get("details") or {},
                    }
                )
            return items
        except Exception as exc:
            raise ExternalServiceError(f"Could not reach Ollama: {exc}") from exc

    def model_info(self, model: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
        cfg = self._config(config)
        try:
            with self._client(cfg) as client:
                response = client.post(f"{cfg['base_url']}/api/show", json={"model": model})
                response.raise_for_status()
            return response.json()
        except Exception as exc:
            raise ExternalServiceError(f"Could not inspect Ollama model '{model}': {exc}") from exc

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
        cfg = self._config(config)
        selected_model = model or cfg["model"]
        if not selected_model:
            raise ExternalServiceError("No Ollama model configured. Select an installed model in Settings.")
        timeout = timeout_seconds or cfg["timeout_seconds"]
        options: dict[str, Any] = {"temperature": temperature}
        if cfg["num_ctx"]:
            options["num_ctx"] = cfg["num_ctx"]
        if cfg["num_predict"]:
            options["num_predict"] = cfg["num_predict"]
        payload: dict[str, Any] = {
            "model": selected_model,
            "prompt": prompt,
            "stream": False,
            "options": options,
        }
        if system:
            payload["system"] = system
        if json_mode:
            payload["format"] = "json"
        try:
            with self._client(cfg, timeout=timeout) as client:
                response = client.post(f"{cfg['base_url']}/api/generate", json=payload)
                response.raise_for_status()
            data = response.json()
            if data.get("error"):
                raise ExternalServiceError(str(data["error"]))
            return str(data.get("response", ""))
        except ExternalServiceError:
            raise
        except Exception as exc:
            raise ExternalServiceError(f"Ollama inference failed: {exc}") from exc

    @staticmethod
    def _extract_embedding(data: dict[str, Any]) -> list[float]:
        embeddings = data.get("embeddings")
        if isinstance(embeddings, list) and embeddings:
            first = embeddings[0]
            if isinstance(first, list):
                return [float(value) for value in first]
        embedding = data.get("embedding")
        if isinstance(embedding, list):
            return [float(value) for value in embedding]
        raise ExternalServiceError("Ollama returned an invalid embedding response")

    def embed(self, text: str, *, config: dict[str, Any] | None = None, timeout_seconds: int | None = None) -> list[float]:
        cfg = self._config(config)
        model = cfg["embedding_model"]
        if not model:
            raise ExternalServiceError("No Ollama embedding model configured")
        timeout = timeout_seconds or cfg["timeout_seconds"]
        try:
            with self._client(cfg, timeout=timeout) as client:
                response = client.post(f"{cfg['base_url']}/api/embed", json={"model": model, "input": [text]})
                if response.status_code == 404:
                    legacy = client.post(f"{cfg['base_url']}/api/embeddings", json={"model": model, "prompt": text})
                    legacy.raise_for_status()
                    return self._extract_embedding(legacy.json())
                response.raise_for_status()
                return self._extract_embedding(response.json())
        except Exception as exc:
            raise ExternalServiceError(f"Ollama embedding failed: {exc}") from exc
