"""
Integration test for the full workflow with mocked LLM.
"""
import asyncio
import pytest
from app.schemas.jd import JDRequirements
from app.schemas.optimize import (
    ClaimCheck,
    EvidenceReport,
    OptimizedResume,
    ProjectEntry,
)
from app.schemas.resume import (
    ContactInfo,
    ExperienceEntry,
    StructuredResume,
)
from app.workflows.graph import build_workflow
pytestmark = pytest.mark.integration
RESUME_TEXT = "KUMAR RAJ\nSkills: Python, FastAPI, PostgreSQL\nExperience: Engineer at Acme"
JD_TEXT = "Hiring Python Backend Developer. Must have Python, FastAPI, PostgreSQL."
def _structured_resume() -> StructuredResume:
    return StructuredResume(
        contact=ContactInfo(full_name="KUMAR RAJ"),
        skills=["Python", "FastAPI", "PostgreSQL"],
        experience=[ExperienceEntry(title="Engineer", company="Acme")],
    )
def _jd() -> JDRequirements:
    return JDRequirements(
        role_title="Python Backend Developer",
        required_skills=["Python", "FastAPI", "PostgreSQL"],
        required_experience_years=3,
    )
def _clean_optimized() -> OptimizedResume:
    return OptimizedResume(
        contact=ContactInfo(full_name="KUMAR RAJ"),
        summary="Backend engineer",
        skills={"Backend": ["Python", "FastAPI"], "Database": ["PostgreSQL"]},
        projects=[
            ProjectEntry(
                name="Apna Bhagalpur",
                description="Healthcare SaaS",
                achievements=["Reduced queries 172 -> 3"],
            )
        ],
        changes_summary=["Grouped skills"],
    )
def _fabricated_optimized() -> OptimizedResume:
    return OptimizedResume(
        contact=ContactInfo(full_name="KUMAR RAJ"),
        summary="Backend engineer with Kubernetes",
        skills={"Cloud": ["Kubernetes", "AWS"]},
        projects=[ProjectEntry(name="Fabricated")],
    )
def _clean_evidence() -> EvidenceReport:
    return EvidenceReport(
        total_claims=1, supported=1, paraphrased_supported=0, unsupported=0,
        claims=[ClaimCheck(claim="Python", field_path="skills", status="supported")],
    )
def _fabricated_evidence() -> EvidenceReport:
    return EvidenceReport(
        total_claims=1, supported=0, paraphrased_supported=0, unsupported=1,
        claims=[ClaimCheck(claim="Kubernetes", field_path="skills", status="unsupported")],
    )
def _patch_all(monkeypatch, optimize_fn, validate_fn):
    async def fake_structure(_text, **_kwargs):
        return _structured_resume()
    async def fake_analyze_jd(_text, **_kwargs):
        return _jd()
    import app.workflows.nodes.structure_resume as sr
    import app.workflows.nodes.analyze_jd as aj
    import app.workflows.nodes.optimize_resume as orr
    import app.workflows.nodes.validate_evidence as ve
    monkeypatch.setattr(sr, "structure_resume", fake_structure)
    monkeypatch.setattr(aj, "analyze_jd", fake_analyze_jd)
    monkeypatch.setattr(orr, "optimize_resume", optimize_fn)
    monkeypatch.setattr(ve, "validate_evidence", validate_fn)
def _run(state):
    graph = build_workflow()
    return asyncio.run(graph.ainvoke(state))
def _base_state():
    return {
        "raw_resume_text": RESUME_TEXT,
        "raw_jd_text": JD_TEXT,
        "links": [],
        "max_retries": 2,
        "retry_count": 0,
    }
def test_graph_passes_first_attempt(monkeypatch):
    async def fake_optimize(**_kwargs):
        return _clean_optimized()
    async def fake_validate(_opt, _orig):
        return _clean_evidence()
    _patch_all(monkeypatch, fake_optimize, fake_validate)
    result = _run(_base_state())
    assert result["status"] == "optimized"
    assert result["retry_count"] == 1
    assert result["evidence_report"].passed is True
def test_graph_retries_when_validation_fails(monkeypatch):
    call_count = {"n": 0}
    async def fake_optimize(**_kwargs):
        call_count["n"] += 1
        if call_count["n"] == 1:
            return _fabricated_optimized()
        return _clean_optimized()
    async def fake_validate(opt, _orig):
        cloud = opt.skills.get("Cloud", [])
        if "Kubernetes" in cloud:
            return _fabricated_evidence()
        return _clean_evidence()
    _patch_all(monkeypatch, fake_optimize, fake_validate)
    result = _run(_base_state())
    assert result["status"] == "optimized"
    assert result["retry_count"] == 2
    assert call_count["n"] == 2
def test_graph_gives_up_after_max_retries(monkeypatch):
    call_count = {"n": 0}
    async def fake_optimize(**_kwargs):
        call_count["n"] += 1
        return _fabricated_optimized()
    async def fake_validate(_opt, _orig):
        return _fabricated_evidence()
    _patch_all(monkeypatch, fake_optimize, fake_validate)
    state = _base_state()
    state["max_retries"] = 2
    result = _run(state)
    assert result["retry_count"] == 3
    assert call_count["n"] == 3