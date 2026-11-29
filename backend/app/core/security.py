"""
File-upload security checks.

All functions in this module are pure (no I/O, no side effects) so they
are trivially unit-testable. The actual file read happens in the router;
here we only validate the metadata and headers.
"""

from pathlib import Path

from app.core.config import settings
from app.core.exceptions import (
    EmptyFileError,
    FileTooLargeError,
    UnsupportedFileTypeError,
)

# Magic-number (file signature) checks.
# We only need to distinguish PDF vs DOCX. Both are binary formats.
_PDF_MAGIC = b"%PDF-"
_DOCX_MAGIC = b"PK\x03\x04"  # ZIP container signature (DOCX is a ZIP)


def validate_extension(filename: str) -> str:
    """
    Return the normalized extension (lowercase, no dot).

    Raises UnsupportedFileTypeError if the extension is not allowed.
    """
    if not filename:
        raise UnsupportedFileTypeError("File name is missing")

    suffix = Path(filename).suffix.lower().lstrip(".")
    if not suffix:
        raise UnsupportedFileTypeError(
            f"File has no extension: {filename!r}"
        )
    if suffix not in settings.allowed_extensions_set:
        raise UnsupportedFileTypeError(
            f"Unsupported file type '.{suffix}'. "
            f"Allowed: {sorted(settings.allowed_extensions_set)}"
        )
    return suffix


def validate_size(content: bytes) -> None:
    """Raise if the uploaded content is empty or exceeds the limit."""
    if not content:
        raise EmptyFileError("Uploaded file is empty")
    if len(content) > settings.max_file_size_bytes:
        raise FileTooLargeError(
            f"File exceeds {settings.max_file_size_mb} MB limit"
        )


def validate_magic_bytes(content: bytes, expected_extension: str) -> None:
    """
    Sanity-check that the file content matches the declared extension.

    This catches the classic "renamed .exe → .pdf" attack, and also
    the more common accidental case of uploading the wrong file type.
    """
    if expected_extension == "pdf":
        if not content.startswith(_PDF_MAGIC):
            raise UnsupportedFileTypeError(
                "File does not look like a valid PDF"
            )
    elif expected_extension == "docx":
        if not content.startswith(_DOCX_MAGIC):
            raise UnsupportedFileTypeError(
                "File does not look like a valid DOCX"
            )
    else:
        # Should never reach here — validate_extension already blocks it.
        raise UnsupportedFileTypeError(
            f"Unexpected extension: {expected_extension!r}"
        )


def validate_upload(filename: str, content: bytes) -> str:
    """
    Run every upload check in order and return the normalized extension.

    This is the single entry point the router should call.
    """
    extension = validate_extension(filename)
    validate_size(content)
    validate_magic_bytes(content, extension)
    return extension