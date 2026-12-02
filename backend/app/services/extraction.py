"""
Text and link extraction from uploaded documents.
Two formats supported:
    - PDF  (via PyMuPDF / fitz)
    - DOCX (via python-docx for text, zipfile+lxml for links)
Text extraction returns normalized plain text.
Link extraction returns a list of {url, text, page} dicts, reading
the PDF annotation layer (the clickable overlays) or the DOCX
relationship layer.
"""
from __future__ import annotations
import io
import re
import zipfile
import fitz  # PyMuPDF
from docx import Document
from lxml import etree
from app.core.exceptions import ExtractionError
from app.schemas.common import FileType
# Collapse runs of whitespace and normalize line endings.
_WHITESPACE_RE = re.compile(r"[ \t\f\v]+")
_NEWLINES_RE = re.compile(r"\r\n?|\n")
def _normalize_text(raw: str) -> str:
    text = _NEWLINES_RE.sub("\n", raw)
    text = _WHITESPACE_RE.sub(" ", text)
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    return text.strip()
# ---------------------------------------------------------------------------
# Text extraction (existing)
# ---------------------------------------------------------------------------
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
    except Exception as exc:
        raise ExtractionError(f"Failed to read PDF: {exc}") from exc
    text = _normalize_text("\n".join(pages))
    if not text:
        raise ExtractionError("PDF contains no extractable text")
    return text
def extract_text_from_docx(content: bytes) -> str:
    """Extract text from DOCX bytes. Raises ExtractionError on failure."""
    try:
        doc = Document(io.BytesIO(content))
    except Exception as exc:
        raise ExtractionError(f"Failed to read DOCX: {exc}") from exc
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
    """Dispatch text extraction on file type."""
    if file_type is FileType.PDF:
        return extract_text_from_pdf(content)
    if file_type is FileType.DOCX:
        return extract_text_from_docx(content)
    raise ExtractionError(f"Unsupported file type: {file_type}")
# ---------------------------------------------------------------------------
# Link extraction (new)
# ---------------------------------------------------------------------------
def extract_links_from_pdf(content: bytes) -> list[dict[str, str]]:
    """
    Extract hyperlink annotations from a PDF.
    Returns a list of {"url", "text", "page"} dicts. The `text` field
    is the visible text near the annotation (e.g., "GitHub", "Live Demo").
    URLs without a visible text label get an empty `text`.
    Never raises on individual link failures - returns partial results.
    """
    links: list[dict[str, str]] = []
    try:
        with fitz.open(stream=content, filetype="pdf") as doc:
            for page_num, page in enumerate(doc):
                try:
                    page_links = page.get_links()
                except Exception:
                    continue
                for link in page_links:
                    uri = link.get("uri", "")
                    if not uri:
                        continue
                    rect = link.get("from")
                    visible = ""
                    if rect is not None:
                        try:
                            visible = page.get_text("text", clip=rect).strip()
                        except Exception:
                            visible = ""
                    links.append({
                        "url": uri,
                        "text": visible,
                        "page": str(page_num + 1),
                    })
    except Exception:
        # Not a valid PDF or fitz failed - return what we have
        return links
    return links
def extract_links_from_docx(content: bytes) -> list[dict[str, str]]:
    """
    Extract external hyperlink relationships from a DOCX file.
    DOCX stores hyperlinks as relationships in
    word/_rels/document.xml.rels. We read that XML directly.
    The `text` field is empty for DOCX links (the relationship XML
    doesn't include the visible label - it's in the body XML, which
    would require a more complex parse). Callers should fall back to
    URL parsing if text is empty.
    """
    links: list[dict[str, str]] = []
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            rels_name = "word/_rels/document.xml.rels"
            if rels_name not in z.namelist():
                return links
            rels_xml = z.read(rels_name)
            root = etree.fromstring(rels_xml)
            ns = {"r": "http://schemas.openxmlformats.org/package/2006/relationships"}
            for rel in root.findall("r:Relationship", ns):
                if rel.get("TargetMode") != "External":
                    continue
                url = rel.get("Target", "").strip()
                if url:
                    links.append({"url": url, "text": "", "page": ""})
    except Exception:
        return links
    return links
def extract_links(
    content: bytes, file_type: FileType
) -> list[dict[str, str]]:
    """Dispatch link extraction on file type."""
    if file_type is FileType.PDF:
        return extract_links_from_pdf(content)
    if file_type is FileType.DOCX:
        return extract_links_from_docx(content)
    return []