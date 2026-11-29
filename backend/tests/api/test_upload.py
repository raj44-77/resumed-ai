"""
API tests for POST /api/v1/resumes/upload.
Uses FastAPI's TestClient to simulate HTTP requests against the app.
Uses in-memory PDF/DOCX generation (same round-trip trick as unit tests).
"""
import io
from pathlib import Path
import pytest
from docx import Document
from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas
from app.main import app
pytestmark = pytest.mark.api
# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture()
def client(tmp_path, monkeypatch):
    """
    TestClient with RESUMED_AI_TEMP_DIR pointed at pytest's tmp_path,
    so tests never touch the real ./temp directory.
    """
    from app.core import config as config_module
    test_settings = config_module.Settings(temp_dir=tmp_path)
    monkeypatch.setattr(config_module, "settings", test_settings)
    # Also patch the already-imported settings references in modules
    # that did 'from app.core.config import settings'.
    import app.utils.file_utils as file_utils
    monkeypatch.setattr(file_utils, "settings", test_settings)
    return TestClient(app), tmp_path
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
# Happy path
# ---------------------------------------------------------------------------
def test_upload_pdf_returns_201(client):
    c, tmp_path = client
    files = {"file": ("resume.pdf", _make_pdf("Hello Resumed AI"), "application/pdf")}
    r = c.post("/api/v1/resumes/upload", files=files)
    assert r.status_code == 201
    body = r.json()
    assert body["file_type"] == "pdf"
    assert body["size_bytes"] > 0
    assert "Hello Resumed AI" in body["text_preview"]
    assert body["text_length"] > 0
    assert body["char_count"] == body["text_length"]
    stored = tmp_path / f"{body['resume_id']}.pdf"
    assert stored.exists()
def test_upload_docx_returns_201(client):
    c, tmp_path = client
    files = {
        "file": (
            "resume.docx",
            _make_docx("Hello Resumed AI"),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    }
    r = c.post("/api/v1/resumes/upload", files=files)
    assert r.status_code == 201
    body = r.json()
    assert body["file_type"] == "docx"
    assert "Hello Resumed AI" in body["text_preview"]
    stored = tmp_path / f"{body['resume_id']}.docx"
    assert stored.exists()
# ---------------------------------------------------------------------------
# Failure paths
# ---------------------------------------------------------------------------
def test_upload_rejects_wrong_extension(client):
    c, _ = client
    files = {"file": ("resume.txt", b"hello", "text/plain")}
    r = c.post("/api/v1/resumes/upload", files=files)
    assert r.status_code == 415
    assert r.json()["error"]["code"] == "unsupported_file_type"
def test_upload_rejects_fake_pdf(client):
    c, _ = client
    files = {"file": ("fake.pdf", b"this is not a pdf", "application/pdf")}
    r = c.post("/api/v1/resumes/upload", files=files)
    # Magic-byte check rejects it as unsupported_file_type (it's not a real PDF).
    # If it got past the magic check, extraction would raise extraction_failed.
    assert r.status_code in (415, 422)
    assert r.json()["error"]["code"] in (
        "unsupported_file_type",
        "extraction_failed",
    )
def test_upload_rejects_empty_file(client):
    c, _ = client
    files = {"file": ("empty.pdf", b"", "application/pdf")}
    r = c.post("/api/v1/resumes/upload", files=files)
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "empty_file"