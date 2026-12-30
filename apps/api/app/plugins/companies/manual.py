from typing import Any

from app.plugins.base import CompanyInfoProviderPlugin, PluginHealth, PluginInfo


class ManualCompanyProvider(CompanyInfoProviderPlugin):
    info = PluginInfo(
        id="companies.manual",
        name="Manual Company Intelligence",
        version="1.0.0",
        plugin_type="company_provider",
        capabilities=["manual", "notes"],
        config_schema={"type": "object", "properties": {}},
    )

    def health(self, config: dict[str, Any] | None = None) -> PluginHealth:
        return PluginHealth(status="healthy", details={"mode": "manual"})

    def execute(self, payload: dict[str, Any] | None = None) -> Any:
        return self.research((payload or {}).get("company_name", ""), (payload or {}).get("config"))

    def research(self, company_name: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
        return {"company_name": company_name, "sources": [], "verified_info": {}, "inferred_info": {}}
