"""
Resume-related schemas.
"""
from __future__ import annotations
from pydantic import BaseModel, Field
from app.schemas.common import FileType
class ContactInfo(BaseModel):
    full_name: str = Field(default="")
    email: str = Field(default="")
    phone: str = Field(default="")
    location: str = Field(default="")
    linkedin: str = Field(default="")
    github: str = Field(default="")
    portfolio: str = Field(default="")
class ExperienceEntry(BaseModel):
    title: str = Field(default="")
    company: str = Field(default="")
    start_date: str = Field(default="")
    end_date: str = Field(default="")
    bullets: list[str] = Field(default_factory=list)
class EducationEntry(BaseModel):
    degree: str = Field(default="")
    institution: str = Field(default="")
    year: str = Field(default="")
    details: str = Field(default="")
class ProjectEntry(BaseModel):
    name: str = Field(default="")
    description: str = Field(default="")
    tech_stack: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    github_url: str = Field(default="")
    demo_url: str = Field(default="")
class StructuredResume(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = Field(default="")
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
class ResumeUploadResponse(BaseModel):
    """Response body for POST /api/v1/resumes/upload."""
    resume_id: str
    file_type: FileType
    size_bytes: int = Field(..., ge=1)
    text_preview: str
    text_length: int = Field(..., ge=0)
    char_count: int = Field(..., ge=0)
    links_count: int = Field(
        default=0,
        description="Number of hyperlinks detected in the uploaded file",
    )