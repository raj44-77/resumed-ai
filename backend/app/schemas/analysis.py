"""
Analysis endpoint schemas.
AnalyzeRequest is the input: a resume_id (previously uploaded) and
a JD text. AnalyzeResponse wraps a MatchReport plus the structured
data used to produce it.
"""
from __future__ import annotations
from pydantic import BaseModel, Field
from app.schemas.jd import JDRequirements
from app.schemas.resume import StructuredResume
from app.services.scoring import MatchReport
class AnalyzeRequest(BaseModel):
    """Request body for POST /api/v1/analysis."""
    resume_id: str = Field(
        ...,
        min_length=1,
        description="ID returned by POST /api/v1/resumes/upload",
    )
    jd_text: str = Field(
        ...,
        min_length=20,
        description="Raw job description text",
    )
class AnalyzeResponse(BaseModel):
    """Response body for POST /api/v1/analysis."""
    report: MatchReport
    resume: StructuredResume
    jd: JDRequirements