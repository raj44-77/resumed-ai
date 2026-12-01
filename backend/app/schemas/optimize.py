"""
Schemas for optimization and evidence validation.
P1-1 changes:
  - OptimizedResume.projects is now list[ProjectEntry] (not list[str])
  - OptimizedResume.skills is now dict[str, list[str]] (category -> skills)
  - New ProjectEntry model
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
class ProjectEntry(BaseModel):
    """A single project with description and achievements."""
    name: str = Field(default="", description="Project name")
    description: str = Field(default="", description="1-3 sentence description")
    tech_stack: list[str] = Field(default_factory=list, description="Technologies used")
    achievements: list[str] = Field(
        default_factory=list,
        description="Quantified outcomes from the original resume",
    )
class OptimizedResume(BaseModel):
    """The LLM's evidence-constrained rewrite of the candidate resume."""
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = Field(default="", description="Rewritten summary")
    skills: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Skills grouped by category",
    )
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(
        default_factory=list,
        description="Projects with full descriptions - never drop these",
    )
    changes_summary: list[str] = Field(
        default_factory=list,
        description="One-line descriptions of what changed",
    )
ClaimStatus = Literal["supported", "paraphrased_supported", "unsupported"]
class ClaimCheck(BaseModel):
    claim: str
    field_path: str
    status: ClaimStatus
    evidence: str = Field(default="")
class EvidenceReport(BaseModel):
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
class OptimizeRequest(BaseModel):
    resume_id: str = Field(..., min_length=1)
    jd_text: str = Field(..., min_length=20)
    template_id: str = Field(default="classic_ats")
class TemplateSummary(BaseModel):
    id: str
    name: str
    description: str
class OptimizeResponse(BaseModel):
    optimized: OptimizedResume
    evidence: EvidenceReport
    match_report: MatchReport
    template: TemplateSummary
    template_html: str
    workflow_status: str
    retry_count: int
    download_formats: list[str] = Field(default_factory=lambda: ["pdf", "docx"])
class ReanalyzeResponse(BaseModel):
    original_score: int
    optimized_score: int
    score_delta: int
    matched_skills: list[str]
    missing_skills: list[str]
    message: str