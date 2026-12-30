from dataclasses import dataclass
from urllib.parse import urljoin

import httpx

from app.core.exceptions import ExternalServiceError, ValidationError
from app.utils.text import validate_external_url


@dataclass
class SafeResponse:
    url: str
    status_code: int
    headers: dict[str, str]
    content: bytes

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")


def safe_get(
    url: str,
    *,
    timeout: float = 15.0,
    max_bytes: int = 1_000_000,
    max_redirects: int = 5,
    headers: dict[str, str] | None = None,
) -> SafeResponse:
    current_url = validate_external_url(url)
    request_headers = {"User-Agent": "CareerOS/0.1 (+local-first)", "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8"}
    if headers:
        request_headers.update(headers)

    redirects = 0
    while redirects <= max_redirects:
        try:
            with httpx.Client(timeout=timeout, follow_redirects=False, headers=request_headers) as client:
                with client.stream("GET", current_url) as response:
                    if response.is_redirect or response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location")
                        if not location:
                            raise ExternalServiceError("Redirect response did not include a location")
                        redirects += 1
                        if redirects > max_redirects:
                            raise ExternalServiceError("Too many redirects while importing URL")
                        current_url = validate_external_url(urljoin(str(response.url), location))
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
