"""
Custom exception hierarchy for Resumed AI.

Each exception maps to an HTTP status code and a stable `code` string
so clients can program against them (not against human-readable messages).

Handlers are registered in main.py via `register_exception_handlers`.
"""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

class ResumedAIError(Exception):
    """Base class for all domain exceptions."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: str = "internal_error"

    def __init__(self, message: str = "An internal error occurred"):
        self.message = message
        super().__init__(message)

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


# ---------------------------------------------------------------------------
# Client errors (4xx)
# ---------------------------------------------------------------------------

class ValidationError(ResumedAIError):
    """Input failed domain-level validation (not Pydantic)."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "validation_error"


class UnsupportedFileTypeError(ResumedAIError):
    """File extension is not in the allowed list."""

    status_code = status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
    code = "unsupported_file_type"


class FileTooLargeError(ResumedAIError):
    """Uploaded file exceeds the configured size limit."""

    status_code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
    code = "file_too_large"


class EmptyFileError(ResumedAIError):
    """Uploaded file is empty or zero bytes."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = "empty_file"


class ExtractionError(ResumedAIError):
    """Could not extract text from the uploaded document."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "extraction_failed"


class NotFoundError(ResumedAIError):
    """Requested resource does not exist."""

    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"


# ---------------------------------------------------------------------------
# Server errors (5xx)
# ---------------------------------------------------------------------------

class LLMError(ResumedAIError):
    """LLM call failed (timeout, rate limit, malformed output)."""

    status_code = status.HTTP_502_BAD_GATEWAY
    code = "llm_error"


class WorkflowError(ResumedAIError):
    """LangGraph workflow failed."""

    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    code = "workflow_error"


class EvidenceValidationError(ResumedAIError):
    """Optimized resume contained claims not supported by the original."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "evidence_validation_failed"


# ---------------------------------------------------------------------------
# Handler registration
# ---------------------------------------------------------------------------

def register_exception_handlers(app: FastAPI) -> None:
    """Attach JSON handlers for every ResumedAIError subclass."""

    @app.exception_handler(ResumedAIError)
    async def _handle_resumed_ai_error(
        request: Request, exc: ResumedAIError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.to_dict()},
        )