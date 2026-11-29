"""
Resume-related API schemas.

The `StructuredResume` model is a *skeleton* for now — it will be filled
in during M2 (LLM-based structuring). The upload endpoint only needs
`ResumeUploadResponse`, which is what this file focuses on.
"""

from pydantic import BaseModel, Field

from app.schemas.common import FileType


class ResumeUploadResponse(BaseModel):
    """Response body for POST /api/v1/resumes/upload."""

    resume_id: str = Field(
        ...,
        description="Opaque ID for the stored resume (used in later endpoints)",
    )
    file_type: FileType = Field(..., description="Detected document type")
    size_bytes: int = Field(..., ge=1, description="File size in bytes")
    text_preview: str = Field(
        ...,
        description="First N characters of extracted text (for sanity check)",
    )
    text_length: int = Field(
        ..., ge=0, description="Total length of extracted text"
    )
    char_count: int = Field(
        ..., ge=0, description="Same as text_length; kept for clarity"
    )