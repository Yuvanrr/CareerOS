import ipaddress
import re
import socket
from urllib.parse import urlparse

TECH_SKILLS = [
    "python", "javascript", "typescript", "java", "kotlin", "go", "rust", "c++", "c#", ".net",
    "react", "next.js", "vue", "angular", "svelte", "node.js", "nodejs", "express", "fastapi",
    "django", "flask", "spring", "rails", "laravel", "sql", "postgresql", "postgres", "mysql",
    "sqlite", "mongodb", "redis", "elasticsearch", "graphql", "rest", "api", "aws", "azure", "gcp",
    "docker", "kubernetes", "terraform", "ci/cd", "github actions", "git", "linux", "bash",
    "machine learning", "deep learning", "nlp", "pytorch", "tensorflow", "pandas", "numpy",
    "data analysis", "etl", "spark", "airflow", "tableau", "power bi", "excel", "agile", "scrum",
]

SKILL_PATTERNS = {skill: re.compile(rf"(?<![a-z0-9+#.]){re.escape(skill)}(?![a-z0-9+#.])", re.IGNORECASE) for skill in TECH_SKILLS}


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def normalize_key(value: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", normalize_text(value).lower()).strip()


def tokenize(value: str | None) -> set[str]:
    return set(re.findall(r"[a-z0-9+#.]+", normalize_key(value)))


def extract_skills(text: str | None) -> list[str]:
    if not text:
        return []
    found = []
    for skill, pattern in SKILL_PATTERNS.items():
        if pattern.search(text):
            found.append(skill)
    return sorted(set(found))


def jaccard_similarity(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


_LOCAL_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata",
    "metadata.google.internal",
}
_LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa", ".corp", ".intranet")


def _ip_is_public(value: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return value.is_global and not (
        value.is_private
        or value.is_loopback
        or value.is_link_local
        or value.is_multicast
        or value.is_reserved
        or value.is_unspecified
    )


def _resolved_addresses_are_public(host: str, port: int | None) -> bool:
    try:
        infos = socket.getaddrinfo(host, port if port is not None else 0, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve host: {host}") from exc
    addresses = {info[4][0] for info in infos}
    if not addresses:
        raise ValueError(f"Could not resolve host: {host}")
    for address in addresses:
        try:
            ip = ipaddress.ip_address(address.split("%")[0])
        except ValueError as exc:
            raise ValueError(f"Resolved address is invalid: {address}") from exc
        if not _ip_is_public(ip):
            raise ValueError("URL resolves to a private, local, or reserved address")
    return True


def validate_external_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only http and https URLs are allowed")
    if not parsed.netloc:
        raise ValueError("URL must include a host")
    if parsed.username or parsed.password:
        raise ValueError("URLs with embedded credentials are not allowed")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("URL has an invalid port") from exc
    host = (parsed.hostname or "").rstrip(".").lower()
    if not host:
        raise ValueError("URL must include a host")
    if host in _LOCAL_HOSTNAMES or host.endswith(_LOCAL_SUFFIXES):
        raise ValueError("Local or internal hostnames are not allowed")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None:
        if not _ip_is_public(ip):
            raise ValueError("Private, local, or reserved IP addresses are not allowed")
        return url
    _resolved_addresses_are_public(host, port)
    return url
