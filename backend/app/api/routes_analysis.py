"""
Analysis endpoint.
POST /api/v1/analysis
Takes a resume_id (from /resumes/upload) and a JD text.
Runs:
  1. Resume text extraction (re-reads stored file)
  2. LLM resume structuring
  3. LLM JD analysis
  4. Deterministic scoring
Returns the full report.
"""
from __future__ import annotations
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
    """
    Locate the stored resume file by ID.
    Tries both supported extensions. Raises NotFoundError if neither exists.
    """
    for ext, ftype in (("pdf", FileType.PDF), ("docx", FileType.DOCX)):
        candidate = settings.temp_dir / f"{resume_id}.{ext}"
        if candidate.exists():
            return candidate, ftype
    raise NotFoundError(f"Resume not found: {resume_id}")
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
    # LLM steps
    structured_resume = await structure_resume(resume_text)
    jd_requirements = await analyze_jd(request.jd_text)
    # Deterministic step
    report = score(structured_resume, jd_requirements)
    return AnalyzeResponse(
        report=report,
        resume=structured_resume,
        jd=jd_requirements,
    )