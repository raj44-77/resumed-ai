"""
Schemas for the optimization and evidence-validation stages.
OptimizedResume is the LLM's structured rewrite output. It has the
same shape as StructuredResume, plus a changes_summary to explain
what the model changed and why.
EvidenceReport is the deterministic validator's output: every claim
in the optimized resume is classified as supported, paraphrased_supported,
or unsupported relative to the original.
M3c: these models are produced/consumed by the optimize_resume and
validate_evidence nodes in the LangGraph workflow.
"""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field
from app.schemas.resume import (
    ContactInfo,
    EducationEntry,
    ExperienceEntry,
)
class OptimizedResume(BaseModel):
    """
    The LLM's evidence-constrained rewrite of the candidate resume.
    Same fields as StructuredResume, plus changes_summary. The LLM is
    instructed to only include information present in the original;
    the evidence validator enforces this.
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
            "One-line descriptions of what was changed vs. the original. "
            "Each entry is human-readable, e.g. 'Reordered skills to "
            "match JD priority'."
        ),
    )
ClaimStatus = Literal["supported", "paraphrased_supported", "unsupported"]
class ClaimCheck(BaseModel):
    """One claim extracted from the optimized resume and its verdict."""
    claim: str = Field(
        ...,
        description="The claim text (skill, metric, title, date, etc.)",
    )
    field_path: str = Field(
        ...,
        description=(
            "Where in the OptimizedResume the claim appears, "
            "e.g. 'skills[2]' or 'experience[0].bullets[1]'"
        ),
    )
    status: ClaimStatus
    evidence: str = Field(
        default="",
        description=(
            "Quoted evidence from the original resume supporting the "
            "claim, or empty if unsupported."
        ),
    )
class EvidenceReport(BaseModel):
    """Full verdict from the evidence validator."""
    total_claims: int = Field(..., ge=0)
    supported: int = Field(..., ge=0)
    paraphrased_supported: int = Field(..., ge=0)
    unsupported: int = Field(..., ge=0)
    claims: list[ClaimCheck] = Field(default_factory=list)
    @property
    def passed(self) -> bool:
        """The optimization is accepted only if zero claims are unsupported."""
        return self.unsupported == 0
    @property
    def violations(self) -> list[str]:
        """Human-readable list of unsupported claims (for retry feedback)."""
        return [
            f"{c.claim} (at {c.field_path})"
            for c in self.claims
            if c.status == "unsupported"
        ]