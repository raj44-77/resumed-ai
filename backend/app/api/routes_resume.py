"""
Resume upload endpoint.
POST /api/v1/resumes/upload
Accepts multipart/form-data with a single file field named 'file'.
Validates extension, size, and magic bytes; extracts text and links;
stores the file and links under a unique ID; returns ResumeUploadResponse.
"""
from __future__ import annotations
import json
from fastapi import APIRouter, File, UploadFile
from app.core.config import settings
from app.core.exceptions import EmptyFileError, ExtractionError
from app.core.security import validate_upload
from app.schemas.common import FileType
from app.schemas.resume import ResumeUploadResponse
from app.services.extraction import extract_links, extract_text
from app.utils.file_utils import new_file_id, save_bytes
router = APIRouter(prefix="/api/v1/resumes", tags=["resumes"])
_PREVIEW_CHARS = 500
@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=201,
    summary="Upload a resume (PDF or DOCX)",
)
async def upload_resume(
    file: UploadFile = File(..., description="Resume file (PDF or DOCX)")
) -> ResumeUploadResponse:
    content = await file.read()
    if not content:
        raise EmptyFileError("Uploaded file is empty")
    filename = file.filename or ""
    extension = validate_upload(filename, content)
    file_type = FileType(extension)
    text = extract_text(content, file_type)
    # Extract links from the annotation layer (PDF) or relationships (DOCX)
    links = extract_links(content, file_type)
    resume_id = new_file_id()
    try:
        save_bytes(content, resume_id, extension)
        # Persist links as JSON alongside the resume file
        links_path = settings.temp_dir / f"{resume_id}_links.json"
        links_path.write_text(
            json.dumps(links, ensure_ascii=False), encoding="utf-8"
        )
    except OSError as exc:
        raise ExtractionError(
            f"Could not store uploaded file: {exc}"
        ) from exc
    preview = text[:_PREVIEW_CHARS]
    return ResumeUploadResponse(
        resume_id=resume_id,
        file_type=file_type,
        size_bytes=len(content),
        text_preview=preview,
        text_length=len(text),
        char_count=len(text),
        links_count=len(links),
    )