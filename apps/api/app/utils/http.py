from dataclasses import dataclass
from urllib.parse import urljoin

import httpcore
import httpx
from httpx._transports.default import HTTPTransport

from app.core.exceptions import ExternalServiceError, ValidationError
from app.utils.text import resolve_external_url


@dataclass
class SafeResponse:
    url: str
    status_code: int
    headers: dict[str, str]
    content: bytes

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")


class _PinnedBackend(httpcore.SyncBackend):
    def __init__(self, addresses: list[str]):
        super().__init__()
        self._addresses = addresses

    def connect_tcp(self, host: str, port: int, timeout: float | None = None, local_address: str | None = None, socket_options=None):
        last_error: Exception | None = None
        for address in self._addresses:
            try:
                return super().connect_tcp(address, port, timeout=timeout, local_address=local_address, socket_options=socket_options)
            except (httpcore.ConnectError, httpcore.ConnectTimeout) as exc:
                last_error = exc
        if last_error is not None:
            raise last_error
        raise httpcore.ConnectError("No validated address available")


class _PinnedTransport(HTTPTransport):
    def __init__(self, addresses: list[str]):
        super().__init__(trust_env=False, http1=True, http2=False, retries=0)
        ssl_context = self._pool._ssl_context
        self._pool = httpcore.ConnectionPool(
            ssl_context=ssl_context,
            max_connections=10,
            max_keepalive_connections=5,
            keepalive_expiry=5.0,
            http1=True,
            http2=False,
            retries=0,
            network_backend=_PinnedBackend(addresses),
        )


def _client_for(url_info: tuple[str, str, int | None, list[str]], *, timeout: float, headers: dict[str, str]) -> httpx.Client:
    return httpx.Client(
        transport=_PinnedTransport(url_info[3]),
        timeout=timeout,
        follow_redirects=False,
        headers=headers,
        trust_env=False,
    )


def safe_get(
    url: str,
    *,
    timeout: float = 15.0,
    max_bytes: int = 1_000_000,
    max_redirects: int = 5,
    headers: dict[str, str] | None = None,
) -> SafeResponse:
    url_info = resolve_external_url(url)
    current_url = url_info[0]
    request_headers = {"User-Agent": "CareerOS/0.1 (+local-first)", "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8"}
    if headers:
        request_headers.update(headers)

    redirects = 0
    while redirects <= max_redirects:
        try:
            with _client_for(url_info, timeout=timeout, headers=request_headers) as client:
                with client.stream("GET", current_url) as response:
                    if response.is_redirect or response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location")
                        if not location:
                            raise ExternalServiceError("Redirect response did not include a location")
                        redirects += 1
                        if redirects > max_redirects:
                            raise ExternalServiceError("Too many redirects while importing URL")
                        url_info = resolve_external_url(urljoin(str(response.url), location))
                        current_url = url_info[0]
                        continue
                    response.raise_for_status()
                    chunks: list[bytes] = []
                    size = 0
                    for chunk in response.iter_bytes():
                        size += len(chunk)
                        if size > max_bytes:
                            raise ExternalServiceError("Imported page exceeds the maximum allowed size")
                        chunks.append(chunk)
                    return SafeResponse(
                        url=str(response.url),
                        status_code=response.status_code,
                        headers=dict(response.headers),
                        content=b"".join(chunks),
                    )
        except httpx.HTTPError as exc:
            raise ExternalServiceError(f"Could not import job URL: {exc}") from exc
        except ValidationError:
            raise
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    raise ExternalServiceError("Too many redirects while importing URL")
