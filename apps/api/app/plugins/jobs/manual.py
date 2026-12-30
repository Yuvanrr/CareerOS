from typing import Any

from app.plugins.base import Plugin, PluginHealth, PluginInfo


class ManualJobSourcePlugin(Plugin):
    info = PluginInfo(
        id="jobs.manual",
        name="Manual Job Entry",
        version="1.0.0",
        plugin_type="job_source",
        capabilities=["create", "import"],
        config_schema={"type": "object", "properties": {}},
    )

    def health(self, config: dict[str, Any] | None = None) -> PluginHealth:
        return PluginHealth(status="healthy", details={"mode": "local_manual"})

    def execute(self, payload: dict[str, Any] | None = None) -> Any:
        return {"accepted": True}

    def search(self, query: dict[str, Any]) -> list[dict[str, Any]]:
        return []
