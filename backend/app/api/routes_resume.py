"""
Resume upload endpoint.
POST /api/v1/resumes/upload
Accepts multipart/form-data with a single file field named 'file'.
Validates extension, size, and magic bytes; extracts text; stores the
file under a unique ID; returns a ResumeUploadResponse.
If extraction fails, the stored file is removed before the error propagates
(no orphan temp files).
"""
from __future__ import annotations
from fastapi import APIRouter, File, UploadFile
from app.core.exceptions import EmptyFileError, ExtractionError
from app.core.security import validate_upload
from app.schemas.common import FileType
from app.schemas.resume import ResumeUploadResponse
from app.services.extraction import extract_text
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
    # 1. Read bytes (UploadFile is a stream; read once, hold in memory).
    content = await file.read()
    if not content:
        raise EmptyFileError("Uploaded file is empty")
    filename = file.filename or ""
    # 2. Validate extension, size, and magic bytes (raises domain exceptions).
    extension = validate_upload(filename, content)
    # 3. Extract text from a FileType.
    file_type = FileType(extension)
    text = extract_text(content, file_type)
    # 4. Persist to temp storage.
    resume_id = new_file_id()
    try:
        save_bytes(content, resume_id, extension)
    except OSError as exc:
        raise ExtractionError(f"Could not store uploaded file: {exc}") from exc
    # 5. Build response.
    preview = text[:_PREVIEW_CHARS]
    return ResumeUploadResponse(
        resume_id=resume_id,
        file_type=file_type,
        size_bytes=len(content),
        text_preview=preview,
        text_length=len(text),
        char_count=len(text),
    )