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

SKILL_ALIASES = {
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "nodejs": "node.js",
    "node.js": "node.js",
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",
    "aws": "aws",
    "amazon web services": "aws",
    "gcp": "gcp",
    "google cloud": "gcp",
    "ci/cd": "ci/cd",
    "continuous integration": "ci/cd",
    "c#": "csharp",
    "csharp": "csharp",
    "c++": "cpp",
    "cpp": "cpp",
    ".net": "dotnet",
    "dotnet": "dotnet",
    "mongo": "mongodb",
    "mongodb": "mongodb",
}


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def normalize_key(value: str | None) -> str:
    return re.sub(r"[^a-z0-9+#.]+", " ", normalize_text(value).lower()).strip()


def canonical_skill(value: str | None) -> str:
    key = normalize_key(value)
    return SKILL_ALIASES.get(key, key)


def tokenize(value: str | None) -> set[str]:
    return set(re.findall(r"[a-z0-9+#.]+", normalize_key(value)))


def contains_skill(text: str | None, skill: str | None) -> bool:
    if not text or not skill:
        return False
    key = canonical_skill(skill)
    if not key:
        return False
    parts = [re.escape(part) for part in key.split()]
    pattern = r"\s+".join(parts)
    return re.search(rf"(?<![a-z0-9+#.]){pattern}(?![a-z0-9+#.])", text, re.IGNORECASE) is not None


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


def _resolved_addresses(host: str, port: int | None) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, port if port is not None else 0, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve host: {host}") from exc
    addresses = []
    seen = set()
    for info in infos:
        address = info[4][0].split("%")[0]
        if address not in seen:
            seen.add(address)
            addresses.append(address)
    if not addresses:
        raise ValueError(f"Could not resolve host: {host}")
    for address in addresses:
        try:
            ip = ipaddress.ip_address(address)
        except ValueError as exc:
            raise ValueError(f"Resolved address is invalid: {address}") from exc
        if not _ip_is_public(ip):
            raise ValueError("URL resolves to a private, local, or reserved address")
    return addresses


def resolve_external_url(url: str) -> tuple[str, str, int | None, list[str]]:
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
        return url, host, port, [str(ip)]
    return url, host, port, _resolved_addresses(host, port)


def validate_external_url(url: str) -> str:
    resolve_external_url(url)
    return url
