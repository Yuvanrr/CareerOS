from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfReader

from app.core.exceptions import ValidationError
from app.plugins.base import PluginHealth, PluginInfo, ResumeProcessorPlugin

_MAX_PDF_PAGES = 100
_MAX_DOCX_PARAGRAPHS = 2000


class DocumentResumeProcessor(ResumeProcessorPlugin):
    info = PluginInfo(
        id="resumes.document",
        name="Local Document Resume Processor",
        version="1.1.0",
        plugin_type="resume_processor",
        capabilities=["pdf", "docx", "text"],
        config_schema={"type": "object", "properties": {}},
    )

    def health(self, config: dict[str, Any] | None = None) -> PluginHealth:
        return PluginHealth(status="healthy", details={"local_only": True})

    def execute(self, payload: dict[str, Any] | None = None) -> Any:
        payload = payload or {}
        return {"text": self.extract_text(payload.get("file_path", ""), payload.get("file_type", ""))}

    def _extract_pdf(self, path: Path) -> str:
        try:
            reader = PdfReader(str(path))
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception as exc:
                    raise ValidationError("PDF is encrypted and cannot be parsed without a password") from exc
            pages = []
            for index, page in enumerate(reader.pages):
                if index >= _MAX_PDF_PAGES:
                    break
                pages.append(page.extract_text() or "")
            return "\n".join(pages)
        except ValidationError:
            raise
        except Exception as exc:
            raise ValidationError("Could not parse PDF resume") from exc

    def _extract_docx(self, path: Path) -> str:
        try:
            document = Document(str(path))
            parts = [paragraph.text for paragraph in document.paragraphs[:_MAX_DOCX_PARAGRAPHS] if paragraph.text]
            for table in document.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        parts.append(" | ".join(cells))
            return "\n".join(parts)
        except ValidationError:
            raise
        except Exception as exc:
            raise ValidationError("Could not parse DOCX resume") from exc

    def extract_text(self, file_path: str, file_type: str) -> str:
        path = Path(file_path)
        suffix = path.suffix.lower().lstrip(".")
        file_type = (file_type or suffix).lower()
        if not path.exists():
            raise ValidationError("Resume file was not found")
        if file_type == "pdf":
            return self._extract_pdf(path)
        if file_type == "docx":
            return self._extract_docx(path)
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
