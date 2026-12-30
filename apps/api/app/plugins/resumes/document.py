from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfReader

from app.core.exceptions import ValidationError
from app.plugins.base import PluginHealth, PluginInfo, ResumeProcessorPlugin


class DocumentResumeProcessor(ResumeProcessorPlugin):
    info = PluginInfo(
        id="resumes.document",
        name="Local Document Resume Processor",
        version="1.0.0",
        plugin_type="resume_processor",
        capabilities=["pdf", "docx", "text"],
        config_schema={"type": "object", "properties": {}},
    )

    def health(self, config: dict[str, Any] | None = None) -> PluginHealth:
        return PluginHealth(status="healthy", details={"local_only": True})

    def execute(self, payload: dict[str, Any] | None = None) -> Any:
        payload = payload or {}
        return {"text": self.extract_text(payload.get("file_path", ""), payload.get("file_type", ""))}

    def extract_text(self, file_path: str, file_type: str) -> str:
        path = Path(file_path)
        suffix = path.suffix.lower().lstrip(".")
        file_type = (file_type or suffix).lower()
        if not path.exists():
            raise ValidationError("Resume file was not found")
        if file_type == "pdf":
            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if file_type == "docx":
            document = Document(str(path))
            return "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text)
        if file_type in {"txt", "md", "text"}:
            return path.read_text(encoding="utf-8", errors="replace")
        raise ValidationError(f"Unsupported resume file type: {file_type}")

    def parse(self, text: str) -> dict[str, Any]:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return {
            "raw_text": text,
            "lines": lines[:200],
            "skills": [],
            "summary": lines[0] if lines else "",
        }
