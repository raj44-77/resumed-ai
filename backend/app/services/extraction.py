"""
Text extraction from uploaded documents.

Two formats are supported in v1:
    - PDF  (via PyMuPDF / fitz)
    - DOCX (via python-docx)

Both functions accept raw bytes and return a normalized string.
Corruption, encryption, and other extraction failures raise ExtractionError.
"""

from __future__ import annotations

import io
import re

import fitz  # PyMuPDF
from docx import Document

from app.core.exceptions import ExtractionError
from app.schemas.common import FileType

# Collapse runs of whitespace and normalize line endings.
_WHITESPACE_RE = re.compile(r"[ \t\f\v]+")
_NEWLINES_RE = re.compile(r"\r\n?|\n")


def _normalize_text(raw: str) -> str:
    """
    Normalize extracted text:
      - unify newlines to \n
      - collapse horizontal whitespace runs to a single space
      - strip trailing whitespace per line
      - trim leading/trailing blank lines
    """
    text = _NEWLINES_RE.sub("\n", raw)
    text = _WHITESPACE_RE.sub(" ", text)
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    return text.strip()


def extract_text_from_pdf(content: bytes) -> str:
    """Extract text from PDF bytes. Raises ExtractionError on failure."""
    try:
        with fitz.open(stream=content, filetype="pdf") as doc:
            if doc.is_encrypted:
                raise ExtractionError(
                    "PDF is password-protected and cannot be read"
                )
            pages = [page.get_text("text") for page in doc]
    except ExtractionError:
        raise
    except Exception as exc:  # noqa: BLE001 — wrap third-party errors
        raise ExtractionError(f"Failed to read PDF: {exc}") from exc

    text = _normalize_text("\n".join(pages))
    if not text:
        raise ExtractionError("PDF contains no extractable text")
    return text


def extract_text_from_docx(content: bytes) -> str:
    """Extract text from DOCX bytes. Raises ExtractionError on failure."""
    try:
        doc = Document(io.BytesIO(content))
    except Exception as exc:  # noqa: BLE001 — wrap third-party errors
        raise ExtractionError(f"Failed to read DOCX: {exc}") from exc

    # Paragraphs (body text) + table cells (resumes often use tables).
    parts: list[str] = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)

    text = _normalize_text("\n".join(parts))
    if not text:
        raise ExtractionError("DOCX contains no extractable text")
    return text


def extract_text(content: bytes, file_type: FileType) -> str:
    """
    Dispatch on file type. This is the function most callers should use.
    """
    if file_type is FileType.PDF:
        return extract_text_from_pdf(content)
    if file_type is FileType.DOCX:
        return extract_text_from_docx(content)
    # Defensive: FileType is a closed enum, but be explicit for readers.
    raise ExtractionError(f"Unsupported file type: {file_type}")