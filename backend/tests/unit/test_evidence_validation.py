"""
Tests for the evidence validation logic (pure Python, no LLM).
"""
import pytest
from app.schemas.optimize import (
    ClaimCheck,
    EvidenceReport,
    OptimizedResume,
    ProjectEntry,
)
pytestmark = pytest.mark.unit
def _claim(status: str, text: str = "x", path: str = "skills") -> ClaimCheck:
    return ClaimCheck(claim=text, field_path=path, status=status)
def test_evidence_report_all_supported():
    r = EvidenceReport(
        total_claims=2, supported=2, paraphrased_supported=0, unsupported=0,
        claims=[_claim("supported"), _claim("supported")],
    )
    assert r.passed is True
    assert r.violations == []
def test_evidence_report_with_paraphrased():
    r = EvidenceReport(
        total_claims=1, supported=0, paraphrased_supported=1, unsupported=0,
        claims=[_claim("paraphrased_supported")],
    )
    assert r.passed is True
def test_evidence_report_single_unsupported_fails():
    r = EvidenceReport(
        total_claims=1, supported=0, paraphrased_supported=0, unsupported=1,
        claims=[_claim("unsupported", "Kubernetes", "skills")],
    )
    assert r.passed is False
    assert "Kubernetes" in r.violations[0]
def test_optimized_resume_defaults():
    o = OptimizedResume()
    assert o.skills == {}
    assert o.projects == []
    assert o.experience == []
    assert o.changes_summary == []
def test_optimized_resume_with_project():
    o = OptimizedResume(
        skills={"Backend": ["Python", "FastAPI"]},
        projects=[
            ProjectEntry(
                name="Apna Bhagalpur",
                description="Healthcare SaaS",
                achievements=["Reduced queries 172 -> 3"],
            )
        ],
    )
    assert "Backend" in o.skills
    assert len(o.projects) == 1
    assert o.projects[0].name == "Apna Bhagalpur"
    assert "172" in o.projects[0].achievements[0]