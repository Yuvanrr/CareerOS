import re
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


def validate_external_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only http and https URLs are allowed")
    if not parsed.netloc:
        raise ValueError("URL must include a host")
    if parsed.username or parsed.password:
        raise ValueError("URLs with embedded credentials are not allowed")
    return url
