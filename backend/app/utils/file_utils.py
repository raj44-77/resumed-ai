"""
Filesystem utilities for temporary upload storage.
Resume and JD files live in RESUMED_AI_TEMP_DIR (default ./temp).
No database. No permanent storage. Files are cleaned up by TTL.
"""
from __future__ import annotations
import uuid
from pathlib import Path
from app.core.config import settings
def ensure_temp_dir() -> Path:
    """Create the configured temp dir if it doesn't exist, and return it."""
    path = settings.temp_dir
    path.mkdir(parents=True, exist_ok=True)
    return path
def new_file_id() -> str:
    """Generate a fresh opaque ID for a stored file."""
    return uuid.uuid4().hex
def save_bytes(content: bytes, file_id: str, extension: str) -> Path:
    """
    Persist the uploaded bytes to <temp>/<file_id>.<extension>.
    Returns the absolute path. Raises OSError if the write fails.
    """
    temp_dir = ensure_temp_dir()
    path = temp_dir / f"{file_id}.{extension}"
    path.write_bytes(content)
    return path.resolve()
def path_for(file_id: str, extension: str) -> Path:
    """Compute the on-disk path for an existing file ID."""
    return (settings.temp_dir / f"{file_id}.{extension}").resolve()
def delete_file(file_id: str, extension: str) -> bool:
    """Delete a stored file. Returns True if it was removed."""
    path = path_for(file_id, extension)
    if path.exists():
        path.unlink()
        return True
    return False