"""
Shared schema types used across multiple domains.

Keep this module small. If a type is only used by one domain,
put it in that domain's schema module instead.
"""

from enum import Enum

from pydantic import BaseModel, Field


class FileType(str, Enum):
    """Supported upload document types."""

    PDF = "pdf"
    DOCX = "docx"


class ErrorDetail(BaseModel):
    """The structured error body returned by all domain exceptions."""

    code: str = Field(..., description="Stable machine-readable error code")
    message: str = Field(..., description="Human-readable error message")


class ErrorResponse(BaseModel):
    """The envelope for every error response."""

    error: ErrorDetail