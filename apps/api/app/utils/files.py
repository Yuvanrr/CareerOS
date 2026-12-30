import re
from pathlib import Path

from fastapi import UploadFile

from app.core.config import Settings
from app.core.exceptions import ValidationError


def safe_filename(filename: str | None, fallback: str = "upload") -> str:
    name = Path(filename or fallback).name
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return name or fallback


def ensure_directory(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def validate_upload(file: UploadFile, settings: Settings) -> tuple[str, int]:
    filename = safe_filename(file.filename)
    suffix = Path(filename).suffix.lower().lstrip(".")
    if suffix not in settings.allowed_extensions_set:
        raise ValidationError(f"Unsupported file type: {suffix or 'unknown'}")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    content_length = getattr(file, "size", None)
    if content_length is not None and content_length > max_bytes:
        raise ValidationError("File exceeds maximum upload size")
    return filename, max_bytes


def save_upload(file: UploadFile, destination_dir: Path, prefix: str, settings: Settings) -> tuple[Path, str, int]:
    filename, max_bytes = validate_upload(file, settings)
    ensure_directory(destination_dir)
    safe_name = f"{prefix}_{safe_filename(filename)}"
    path = destination_dir / safe_name
    size = 0
    with path.open("wb") as out:
        while chunk := file.file.read(1024 * 1024):
            size += len(chunk)
            if size > max_bytes:
                path.unlink(missing_ok=True)
                raise ValidationError("File exceeds maximum upload size")
            out.write(chunk)
    return path, filename, size
