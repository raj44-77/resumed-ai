"""
Tests for the evidence validation logic (pure Python, no LLM).
The LLM prompt itself is tested in test_validate_evidence_prompt.py.
Here we test the data model - the EvidenceReport / ClaimCheck logic
that determines pass/fail and produces violations.
"""
import pytest
from app.schemas.optimize import (
    ClaimCheck,
    EvidenceReport,
    OptimizedResume,
)
pytestmark = pytest.mark.unit
def _claim(status: str, text: str = "x", path: str = "skills[0]") -> ClaimCheck:
    return ClaimCheck(claim=text, field_path=path, status=status)
def test_evidence_report_all_supported():
    r = EvidenceReport(
        total_claims=2,
        supported=2,
        paraphrased_supported=0,
        unsupported=0,
        claims=[_claim("supported"), _claim("supported")],
    )
    assert r.passed is True
    assert r.violations == []
def test_evidence_report_with_paraphrased():
    r = EvidenceReport(
        total_claims=1,
        supported=0,
        paraphrased_supported=1,
        unsupported=0,
        claims=[_claim("paraphrased_supported")],
    )
    assert r.passed is True
    assert r.violations == []
def test_evidence_report_single_unsupported_fails():
    r = EvidenceReport(
        total_claims=1,
        supported=0,
        paraphrased_supported=0,
        unsupported=1,
        claims=[_claim("unsupported", "Kubernetes", "skills[3]")],
    )
    assert r.passed is False
    assert "Kubernetes" in r.violations[0]
    assert "skills[3]" in r.violations[0]
def test_evidence_report_multiple_violations_format():
    r = EvidenceReport(
        total_claims=3,
        supported=1,
        paraphrased_supported=0,
        unsupported=2,
        claims=[
            _claim("supported"),
            _claim("unsupported", "Kubernetes", "skills[3]"),
            _claim("unsupported", "AWS", "skills[4]"),
        ],
    )
    assert r.passed is False
    assert len(r.violations) == 2
    assert any("Kubernetes" in v for v in r.violations)
    assert any("AWS" in v for v in r.violations)
def test_optimized_resume_defaults():
    o = OptimizedResume()
    assert o.skills == []
    assert o.experience == []
    assert o.education == []
    assert o.changes_summary == []
def test_optimized_resume_accepts_full_data():
    o = OptimizedResume(
        summary="Backend engineer",
        skills=["Python", "FastAPI"],
        changes_summary=["Reordered skills"],
    )
    assert o.summary == "Backend engineer"
    assert len(o.skills) == 2
    assert o.changes_summary == ["Reordered skills"]