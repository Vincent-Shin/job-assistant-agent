from __future__ import annotations

from io import BytesIO
from typing import Callable

from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Unable to decode text file with supported encodings.")


def _extract_from_pdf(data: bytes) -> str:
    reader = PdfReader(BytesIO(data))
    text_parts = [(page.extract_text() or "") for page in reader.pages]
    return "\n".join(text_parts).strip()


def _extract_from_docx(data: bytes) -> str:
    try:
        from docx import Document
    except Exception as exc:
        raise ValueError("DOCX support is unavailable. Install python-docx.") from exc

    doc = Document(BytesIO(data))
    return "\n".join(paragraph.text for paragraph in doc.paragraphs).strip()


def extract_resume_text(filename: str, data: bytes) -> str:
    if not filename:
        raise ValueError("Resume file must include a filename.")
    if not data:
        raise ValueError("Resume file is empty.")

    lower = filename.lower()
    parser: Callable[[bytes], str] | None = None
    if lower.endswith(".pdf"):
        parser = _extract_from_pdf
    elif lower.endswith(".docx"):
        parser = _extract_from_docx
    elif lower.endswith(".txt") or lower.endswith(".md"):
        parser = _decode_text

    if parser is None:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported resume file type. Use one of: {allowed}.")

    text = parser(data).strip()
    if len(text) < 20:
        raise ValueError("Resume text is too short after parsing.")
    return text
