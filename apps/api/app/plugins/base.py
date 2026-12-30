from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class PluginInfo:
    id: str
    name: str
    version: str
    plugin_type: str
    capabilities: list[str] = field(default_factory=list)
    config_schema: dict[str, Any] = field(default_factory=dict)


@dataclass
class PluginHealth:
    status: str
    error: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


class Plugin(ABC):
    info: PluginInfo

    @abstractmethod
    def health(self, config: dict[str, Any] | None = None) -> PluginHealth:
        raise NotImplementedError

    @abstractmethod
    def execute(self, payload: dict[str, Any] | None = None) -> Any:
        raise NotImplementedError


class JobSourcePlugin(Plugin):
    @abstractmethod
    def search(self, query: dict[str, Any]) -> list[dict[str, Any]]:
        raise NotImplementedError


class AIProviderPlugin(Plugin):
    @abstractmethod
    def complete(self, prompt: str, *, system: str | None = None, model: str | None = None, json_mode: bool = False, temperature: float = 0.2, timeout_seconds: int | None = None, config: dict[str, Any] | None = None) -> str:
        raise NotImplementedError

    @abstractmethod
    def list_models(self, config: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        raise NotImplementedError


class ResumeProcessorPlugin(Plugin):
    @abstractmethod
    def extract_text(self, file_path: str, file_type: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def parse(self, text: str) -> dict[str, Any]:
        raise NotImplementedError


class CompanyInfoProviderPlugin(Plugin):
    @abstractmethod
    def research(self, company_name: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
        raise NotImplementedError
