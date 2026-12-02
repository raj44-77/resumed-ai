"""
Analysis endpoint.
POST /api/v1/analysis
Loads the stored resume + links, runs structure_resume with links,
analyzes the JD, scores, and returns the full report.
"""
from __future__ import annotations
import json
from pathlib import Path
from fastapi import APIRouter
from app.core.config import settings
from app.core.exceptions import NotFoundError, ValidationError
from app.prompts.analyze_jd import analyze_jd
from app.prompts.structure_resume import structure_resume
from app.schemas.analysis import AnalyzeRequest, AnalyzeResponse
from app.schemas.common import FileType
from app.services.extraction import extract_text
from app.services.scoring import score
router = APIRouter(prefix="/api/v1", tags=["analysis"])
def _find_resume_file(resume_id: str) -> tuple[Path, FileType]:
    for ext, ftype in (("pdf", FileType.PDF), ("docx", FileType.DOCX)):
        candidate = settings.temp_dir / f"{resume_id}.{ext}"
        if candidate.exists():
            return candidate, ftype
    raise NotFoundError(f"Resume not found: {resume_id}")
def _load_links(resume_id: str) -> list[dict[str, str]]:
    """Load stored links for a resume. Returns empty list if missing."""
    path = settings.temp_dir / f"{resume_id}_links.json"
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
@router.post(
    "/analysis",
    response_model=AnalyzeResponse,
    summary="Analyze a resume against a job description",
)
async def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    if not request.jd_text.strip():
        raise ValidationError("jd_text must not be empty")
    path, file_type = _find_resume_file(request.resume_id)
    raw_bytes = path.read_bytes()
    resume_text = extract_text(raw_bytes, file_type)
    links = _load_links(request.resume_id)
    structured_resume = await structure_resume(resume_text, links=links)
    jd_requirements = await analyze_jd(request.jd_text)
    report = score(structured_resume, jd_requirements)
    return AnalyzeResponse(
        report=report,
        resume=structured_resume,
        jd=jd_requirements,
    )