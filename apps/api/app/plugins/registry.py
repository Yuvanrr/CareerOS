from typing import Any

from app.plugins.base import Plugin, PluginHealth, PluginInfo
from app.plugins.ai.ollama import OllamaAIProvider
from app.plugins.companies.manual import ManualCompanyProvider
from app.plugins.jobs.manual import ManualJobSourcePlugin
from app.plugins.jobs.url_import import UrlImportPlugin
from app.plugins.resumes.document import DocumentResumeProcessor


class PluginRegistry:
    def __init__(self):
        self._plugins: dict[str, Plugin] = {}

    def register(self, plugin: Plugin) -> None:
        self._plugins[plugin.info.id] = plugin

    def get(self, plugin_id: str) -> Plugin | None:
        return self._plugins.get(plugin_id)

    def all(self) -> list[Plugin]:
        return list(self._plugins.values())

    def info(self) -> list[PluginInfo]:
        return [plugin.info for plugin in self._plugins.values()]

    def health(self, plugin_id: str, config: dict[str, Any] | None = None) -> PluginHealth:
        plugin = self.get(plugin_id)
        if plugin is None:
            return PluginHealth(status="error", error="Plugin not found")
        try:
            return plugin.health(config)
        except Exception as exc:
            return PluginHealth(status="error", error=str(exc))

    def require(self, plugin_id: str) -> Plugin:
        plugin = self.get(plugin_id)
        if plugin is None:
            raise KeyError(f"Plugin not found: {plugin_id}")
        return plugin


_registry: PluginRegistry | None = None


def get_registry() -> PluginRegistry:
    global _registry
    if _registry is None:
        _registry = PluginRegistry()
        for plugin in [
            ManualJobSourcePlugin(),
            UrlImportPlugin(),
            OllamaAIProvider(),
            DocumentResumeProcessor(),
            ManualCompanyProvider(),
        ]:
            _registry.register(plugin)
    return _registry
