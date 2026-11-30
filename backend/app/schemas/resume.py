"""
Resume-related schemas.
Two models live here:
  - StructuredResume:   the LLM-populated candidate profile
  - ResumeUploadResponse: the API contract for the upload endpoint
"""
from __future__ import annotations
from pydantic import BaseModel, Field
from app.schemas.common import FileType
# ---------------------------------------------------------------------------
# LLM-populated structured resume (used by LangChain with_structured_output)
# ---------------------------------------------------------------------------
class ContactInfo(BaseModel):
    """Contact details extracted from the resume header."""
    full_name: str = Field(default="", description="Candidate full name")
    email: str = Field(default="", description="Email address")
    phone: str = Field(default="", description="Phone number")
    location: str = Field(default="", description="City / region")
    linkedin: str = Field(default="", description="LinkedIn URL or handle")
    github: str = Field(default="", description="GitHub URL or handle")
    portfolio: str = Field(default="", description="Portfolio / website URL")
class ExperienceEntry(BaseModel):
    """A single work-experience entry."""
    title: str = Field(default="", description="Job title")
    company: str = Field(default="", description="Company name")
    start_date: str = Field(default="", description="Start date (any format)")
    end_date: str = Field(default="", description="End date or 'Present'")
    bullets: list[str] = Field(
        default_factory=list,
        description="Bullet points (responsibilities / achievements)",
    )
class EducationEntry(BaseModel):
    """A single education entry."""
    degree: str = Field(default="", description="Degree / qualification")
    institution: str = Field(default="", description="Institution name")
    year: str = Field(default="", description="Graduation year or range")
    details: str = Field(default="", description="Honours, GPA, coursework")
class StructuredResume(BaseModel):
    """The LLM's structured representation of a candidate resume."""
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = Field(default="", description="Professional summary")
    skills: list[str] = Field(
        default_factory=list,
        description="Technical and professional skills (deduplicated)",
    )
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[str] = Field(
        default_factory=list,
        description="Project names or one-line summaries",
    )
# ---------------------------------------------------------------------------
# Upload endpoint response (unchanged)
# ---------------------------------------------------------------------------
class ResumeUploadResponse(BaseModel):
    """Response body for POST /api/v1/resumes/upload."""
    resume_id: str = Field(
        ...,
        description="Opaque ID for the stored resume (used in later endpoints)",
    )
    file_type: FileType = Field(..., description="Detected document type")
    size_bytes: int = Field(..., ge=1, description="File size in bytes")
    text_preview: str = Field(
        ...,
        description="First N characters of extracted text (for sanity check)",
    )
    text_length: int = Field(
        ..., ge=0, description="Total length of extracted text"
    )
    char_count: int = Field(
        ..., ge=0, description="Same as text_length; kept for clarity"
    )