"""
Job-description schemas.
JDRequirements is the LLM-populated structure for a single JD.
"""
from __future__ import annotations
from pydantic import BaseModel, Field
class JDRequirements(BaseModel):
    """The LLM's structured representation of a job description."""
    role_title: str = Field(default="", description="Job title")
    company: str = Field(default="", description="Hiring company, if stated")
    required_skills: list[str] = Field(
        default_factory=list,
        description="Must-have technical and professional skills",
    )
    preferred_skills: list[str] = Field(
        default_factory=list,
        description="Nice-to-have or bonus skills",
    )
    required_experience_years: int | None = Field(
        default=None,
        description="Minimum years of experience required, if stated",
    )
    qualifications: list[str] = Field(
        default_factory=list,
        description="Required degrees, certifications, or equivalent",
    )
    responsibilities: list[str] = Field(
        default_factory=list,
        description="Key duties and responsibilities",
    )