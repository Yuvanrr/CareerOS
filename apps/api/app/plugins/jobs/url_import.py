from html.parser import HTMLParser
from typing import Any

import httpx

from app.core.exceptions import ExternalServiceError, ValidationError
from app.plugins.base import JobSourcePlugin, Plugin, PluginHealth, PluginInfo
from app.utils.text import validate_external_url


class _MetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.description = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            name = (attrs_dict.get("name") or attrs_dict.get("property") or "").lower()
            content = attrs_dict.get("content", "")
            if name in {"description", "og:description"} and content:
                self.description = content

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


class UrlImportPlugin(JobSourcePlugin):
    info = PluginInfo(
        id="jobs.url_import",
        name="Job URL Import",
        version="1.0.0",
        plugin_type="job_source",
        capabilities=["import_url"],
        config_schema={
            "type": "object",
            "properties": {"timeout_seconds": {"type": "integer", "default": 15}},
        },
    )

    def health(self, config: dict[str, Any] | None = None) -> PluginHealth:
        return PluginHealth(status="healthy", details={"mode": "single_page_import"})

    def execute(self, payload: dict[str, Any] | None = None) -> Any:
        return self.import_url((payload or {}).get("url", ""), (payload or {}).get("config") or {})

    def search(self, query: dict[str, Any]) -> list[dict[str, Any]]:
        return []

    def import_url(self, url: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            safe_url = validate_external_url(url)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        timeout = float((config or {}).get("timeout_seconds", 15))
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": "CareerOS/0.1 (+local-first)"}) as client:
                response = client.get(safe_url)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ExternalServiceError(f"Could not import job URL: {exc}") from exc
        content_type = response.headers.get("content-type", "")
        if "html" not in content_type and "text" not in content_type:
            raise ValidationError("URL did not return HTML or text content")
        parser = _MetaParser()
        parser.feed(response.text[:500_000])
        title = " ".join(parser.title.split()) or safe_url
        description = " ".join(parser.description.split())
        return {
            "url": str(response.url),
            "title": title,
            "description": description or response.text[:4000],
            "content_type": content_type,
        }
