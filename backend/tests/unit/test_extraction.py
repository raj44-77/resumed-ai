"""
Unit tests for the extraction service.

These tests are self-contained: they *generate* minimal PDF and DOCX
files in-memory using reportlab and python-docx, then feed the bytes
into our extractor. No fixture files required.

This is called a round-trip test: if our extraction produced text
that doesn't match what we wrote, the test fails.
"""

import io

import pytest
from docx import Document
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

from app.core.exceptions import ExtractionError
from app.schemas.common import FileType
from app.services.extraction import (
    extract_text,
    extract_text_from_docx,
    extract_text_from_pdf,
)

pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------
# Helpers — build in-memory documents
# ---------------------------------------------------------------------------

def _make_pdf(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=LETTER)
    c.drawString(72, 720, text)
    c.save()
    return buf.getvalue()


def _make_docx(text: str) -> bytes:
    doc = Document()
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def test_extract_pdf_contains_text():
    content = _make_pdf("Hello Resumed AI")
    text = extract_text_from_pdf(content)
    assert "Hello Resumed AI" in text


def test_extract_pdf_rejects_garbage():
    with pytest.raises(ExtractionError):
        extract_text_from_pdf(b"not a real pdf")


# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------

def test_extract_docx_contains_text():
    content = _make_docx("Hello Resumed AI")
    text = extract_text_from_docx(content)
    assert "Hello Resumed AI" in text


def test_extract_docx_rejects_garbage():
    with pytest.raises(ExtractionError):
        extract_text_from_docx(b"not a real docx")


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

def test_extract_dispatches_to_pdf():
    content = _make_pdf("Dispatcher test")
    assert "Dispatcher test" in extract_text(content, FileType.PDF)


def test_extract_dispatches_to_docx():
    content = _make_docx("Dispatcher test")
    assert "Dispatcher test" in extract_text(content, FileType.DOCX)


def test_extract_normalizes_whitespace():
    content = _make_docx("Line one\n\n\nLine two   with   spaces")
    text = extract_text_from_docx(content)
    assert "Line one" in text
    assert "Line two with spaces" in text