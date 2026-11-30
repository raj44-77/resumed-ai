"""
Schemas for the optimization and evidence-validation stages.
Contains:
    - OptimizedResume:   the LLM's structured rewrite output
    - ClaimCheck:        one claim + verdict
    - EvidenceReport:    the validator's verdict
    - OptimizeRequest:   the POST /api/v1/optimize body
    - OptimizeResponse:  the response (optimized + evidence + score)
    - TemplateSummary:   lightweight template info for the picker
"""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field
from app.schemas.resume import (
    ContactInfo,
    EducationEntry,
    ExperienceEntry,
)
from app.services.scoring import MatchReport
# ---------------------------------------------------------------------------
# LLM output models
# ---------------------------------------------------------------------------
class OptimizedResume(BaseModel):
    """
    The LLM's evidence-constrained rewrite of the candidate resume.
    """
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = Field(default="", description="Rewritten summary")
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    changes_summary: list[str] = Field(
        default_factory=list,
        description=(
            "One-line descriptions of what was changed vs. the original."
        ),
    )
ClaimStatus = Literal["supported", "paraphrased_supported", "unsupported"]
class ClaimCheck(BaseModel):
    """One claim extracted from the optimized resume and its verdict."""
    claim: str = Field(..., description="The claim text")
    field_path: str = Field(..., description="Where the claim appears")
    status: ClaimStatus
    evidence: str = Field(default="", description="Quoted supporting evidence")
class EvidenceReport(BaseModel):
    """Full verdict from the evidence validator."""
    total_claims: int = Field(..., ge=0)
    supported: int = Field(..., ge=0)
    paraphrased_supported: int = Field(..., ge=0)
    unsupported: int = Field(..., ge=0)
    claims: list[ClaimCheck] = Field(default_factory=list)
    @property
    def passed(self) -> bool:
        return self.unsupported == 0
    @property
    def violations(self) -> list[str]:
        return [
            f"{c.claim} (at {c.field_path})"
            for c in self.claims
            if c.status == "unsupported"
        ]
# ---------------------------------------------------------------------------
# API request/response models
# ---------------------------------------------------------------------------
class OptimizeRequest(BaseModel):
    """Request body for POST /api/v1/optimize."""
    resume_id: str = Field(
        ...,
        min_length=1,
        description="ID from POST /api/v1/resumes/upload",
    )
    jd_text: str = Field(
        ...,
        min_length=20,
        description="Raw job description text",
    )
    template_id: str = Field(
        default="classic_ats",
        description="Template ID (see GET /api/v1/templates)",
    )
class TemplateSummary(BaseModel):
    """Lightweight template info for the picker."""
    id: str
    name: str
    description: str
class OptimizeResponse(BaseModel):
    """Response body for POST /api/v1/optimize."""
    optimized: OptimizedResume
    evidence: EvidenceReport
    match_report: MatchReport
    template: TemplateSummary
    template_html: str = Field(
        ...,
        description="HTML preview of the optimized resume (inline-styled)",
    )
    workflow_status: str
    retry_count: int
    download_formats: list[str] = Field(
        default_factory=lambda: ["pdf", "docx"],
        description="Formats available for GET /api/v1/download/{id}",
    )
class ReanalyzeResponse(BaseModel):
    """Response body for POST /api/v1/optimize/{id}/reanalyze."""
    original_score: int
    optimized_score: int
    score_delta: int
    matched_skills: list[str]
    missing_skills: list[str]
    message: str