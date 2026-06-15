from __future__ import annotations

from io import BytesIO
from pathlib import Path

try:
    from docx import Document
except Exception:  # pragma: no cover
    Document = None  # type: ignore[assignment]

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover
    PdfReader = None  # type: ignore[assignment]


class ResumeParserError(ValueError):
    """Raised when resume parsing fails."""


class ResumeParser:
    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}

    def __init__(self, max_upload_size_bytes: int = 8 * 1024 * 1024):
        self.max_upload_size_bytes = max_upload_size_bytes

    @staticmethod
    def _normalize(text: str) -> str:
        return " ".join(text.replace("\x00", " ").split())

    def _extract_pdf(self, payload: bytes) -> str:
        if PdfReader is None:
            raise ResumeParserError("PDF support is unavailable. Install pypdf.")
        reader = PdfReader(BytesIO(payload))
        parts: list[str] = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        return self._normalize(" ".join(parts))

    def _extract_docx(self, payload: bytes) -> str:
        if Document is None:
            raise ResumeParserError("DOCX support is unavailable. Install python-docx.")
        doc = Document(BytesIO(payload))
        parts = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
        return self._normalize(" ".join(parts))

    def _extract_txt(self, payload: bytes) -> str:
        try:
            return self._normalize(payload.decode("utf-8"))
        except UnicodeDecodeError:
            return self._normalize(payload.decode("cp1256", errors="ignore"))

    def parse_bytes(self, file_name: str, payload: bytes) -> str:
        extension = Path(file_name).suffix.lower()
        if extension not in self.SUPPORTED_EXTENSIONS:
            supported = ", ".join(sorted(self.SUPPORTED_EXTENSIONS))
            raise ResumeParserError(f"Unsupported file extension '{extension}'. Use: {supported}.")

        if not payload:
            raise ResumeParserError("Uploaded file is empty.")
        if len(payload) > self.max_upload_size_bytes:
            limit_mb = round(self.max_upload_size_bytes / (1024 * 1024), 1)
            raise ResumeParserError(f"File size exceeds limit ({limit_mb} MB).")

        if extension == ".pdf":
            text = self._extract_pdf(payload)
        elif extension == ".docx":
            text = self._extract_docx(payload)
        else:
            text = self._extract_txt(payload)

        if len(text) < 40:
            raise ResumeParserError("Extracted text is too short. Please upload a clearer CV.")
        return text
