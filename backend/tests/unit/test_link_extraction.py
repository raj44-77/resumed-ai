"""
Tests for link extraction from PDF and DOCX.
Uses a synthetic PDF built with reportlab (with a real hyperlink
annotation) to verify link extraction works.
"""
import io
import pytest
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas
from app.services.extraction import (
    extract_links,
    extract_links_from_pdf,
)
from app.schemas.common import FileType
pytestmark = pytest.mark.unit
def _make_pdf_with_link(url: str, text: str) -> bytes:
    """Build a PDF with a single clickable link annotation."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=LETTER)
    c.drawString(72, 720, text)
    c.linkURL(
        url,
        (70, 715, 72 + len(text) * 6, 735),
        relative=0,
        thickness=0,
    )
    c.save()
    return buf.getvalue()
def test_extract_links_from_pdf_returns_url():
    content = _make_pdf_with_link(
        "https://github.com/test/project", "GitHub"
    )
    links = extract_links_from_pdf(content)
    assert len(links) >= 1
    urls = [l["url"] for l in links]
    assert "https://github.com/test/project" in urls
def test_extract_links_dispatches_on_pdf():
    content = _make_pdf_with_link("https://example.com", "Example")
    links = extract_links(content, FileType.PDF)
    assert any(l["url"] == "https://example.com" for l in links)
def test_extract_links_handles_garbage():
    links = extract_links_from_pdf(b"not a pdf at all")
    assert links == []
def test_extract_links_includes_page_number():
    content = _make_pdf_with_link("https://example.com", "Example")
    links = extract_links_from_pdf(content)
    assert all("page" in l for l in links)
    assert links[0]["page"] == "1"