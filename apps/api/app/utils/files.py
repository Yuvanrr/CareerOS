import re
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import Settings
from app.core.exceptions import ValidationError


def safe_filename(filename: str | None, fallback: str = "upload") -> str:
    name = Path(filename or fallback).name
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return (name[:120] or fallback)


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


def _signature_matches(file: UploadFile, suffix: str) -> bool:
    if suffix not in {"pdf", "docx"}:
        return True
    stream = getattr(file, "file", None)
    if stream is None or not hasattr(stream, "seek"):
        return False
    try:
        stream.seek(0)
        header = stream.read(8)
        stream.seek(0)
    except Exception as exc:
        raise ValidationError("Uploaded file could not be read") from exc
    if suffix == "pdf":
        return header.startswith(b"%PDF")
    if suffix == "docx":
        return header.startswith(b"PK")
    return True


def save_upload(file: UploadFile, destination_dir: Path, prefix: str, settings: Settings) -> tuple[Path, str, int]:
    filename, max_bytes = validate_upload(file, settings)
    suffix = Path(filename).suffix.lower().lstrip(".")
    if not _signature_matches(file, suffix):
        raise ValidationError("Uploaded file content does not match its extension")
    ensure_directory(destination_dir)
    safe_name = f"{prefix}_{uuid.uuid4().hex[:10]}_{safe_filename(filename)}"
    path = destination_dir / safe_name
    size = 0
    try:
        with path.open("wb") as out:
            while chunk := file.file.read(1024 * 1024):
                size += len(chunk)
                if size > max_bytes:
                    raise ValidationError("File exceeds maximum upload size")
                out.write(chunk)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path, filename, size
