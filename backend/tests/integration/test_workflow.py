"""
Integration test for the full LangGraph workflow with mocked LLM.
Strategy: monkeypatch the node-level functions (structure_resume,
analyze_jd, optimize_resume, validate_evidence) instead of mocking the
LLM itself. This is simpler and more robust.
No real LLM calls. Runs in <1 second. CI-safe.
"""
import asyncio
import pytest
from app.schemas.jd import JDRequirements
from app.schemas.optimize import (
    ClaimCheck,
    EvidenceReport,
    OptimizedResume,
)
from app.schemas.resume import (
    ContactInfo,
    ExperienceEntry,
    StructuredResume,
)
from app.workflows.graph import build_workflow
pytestmark = pytest.mark.integration
RESUME_TEXT = (
    "KUMAR RAJ\nSoftware Engineer\n"
    "Skills: Python, FastAPI, PostgreSQL\n"
    "Experience: Software Engineer at Acme Corp (2023-Present)"
)
JD_TEXT = "Hiring Python Backend Developer. Must have Python, FastAPI, PostgreSQL. 3+ years."
def _structured_resume() -> StructuredResume:
    return StructuredResume(
        contact=ContactInfo(full_name="KUMAR RAJ"),
        summary="Software Engineer",
        skills=["Python", "FastAPI", "PostgreSQL"],
        experience=[
            ExperienceEntry(
                title="Software Engineer",
                company="Acme Corp",
                start_date="2023",
                end_date="Present",
            )
        ],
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
        summary="Backend engineer with Python and FastAPI.",
        skills=["Python", "FastAPI", "PostgreSQL"],
        changes_summary=["Reordered skills"],
    )
def _fabricated_optimized() -> OptimizedResume:
    return OptimizedResume(
        contact=ContactInfo(full_name="KUMAR RAJ"),
        summary="Backend engineer with Kubernetes and AWS experience.",
        skills=["Python", "FastAPI", "PostgreSQL", "Kubernetes", "AWS"],
        changes_summary=["Added skills (FABRICATED)"],
    )
def _clean_evidence() -> EvidenceReport:
    return EvidenceReport(
        total_claims=1,
        supported=1,
        paraphrased_supported=0,
        unsupported=0,
        claims=[ClaimCheck(claim="Python", field_path="skills[0]", status="supported")],
    )
def _fabricated_evidence() -> EvidenceReport:
    return EvidenceReport(
        total_claims=2,
        supported=0,
        paraphrased_supported=0,
        unsupported=2,
        claims=[
            ClaimCheck(claim="Kubernetes", field_path="skills[3]", status="unsupported"),
            ClaimCheck(claim="AWS", field_path="skills[4]", status="unsupported"),
        ],
    )
def _patch_all(monkeypatch, *, optimize_fn, validate_fn):
    async def fake_structure(_text):
        return _structured_resume()
    async def fake_analyze_jd(_text):
        return _jd()
    import app.workflows.nodes.structure_resume as sr
    import app.workflows.nodes.analyze_jd as aj
    import app.workflows.nodes.optimize_resume as orr
    import app.workflows.nodes.validate_evidence as ve
    monkeypatch.setattr(sr, "structure_resume", fake_structure)
    monkeypatch.setattr(aj, "analyze_jd", fake_analyze_jd)
    monkeypatch.setattr(orr, "optimize_resume", optimize_fn)
    monkeypatch.setattr(ve, "validate_evidence", validate_fn)
def _run(state: dict):
    graph = build_workflow()
    return asyncio.run(graph.ainvoke(state))
def _base_state() -> dict:
    return {
        "raw_resume_text": RESUME_TEXT,
        "raw_jd_text": JD_TEXT,
        "max_retries": 2,
        "retry_count": 0,
    }
def test_graph_passes_first_attempt(monkeypatch):
    """Happy path: optimizer returns clean output, validator passes."""
    async def fake_optimize(**_kwargs):
        return _clean_optimized()
    async def fake_validate(_opt, _orig):
        return _clean_evidence()
    _patch_all(monkeypatch, optimize_fn=fake_optimize, validate_fn=fake_validate)
    result = _run(_base_state())
    assert result["status"] == "optimized"
    assert result.get("error") is None
    assert result["retry_count"] == 1
    assert result["evidence_report"].passed is True
    assert result["evidence_report"].unsupported == 0
    # The real deterministic scorer runs: perfect match -> 100
    assert result["match_report"].overall_score == 100
def test_graph_retries_when_validation_fails(monkeypatch):
    """First attempt fabricates, second attempt is clean."""
    call_count = {"n": 0}
    async def fake_optimize(**_kwargs):
        call_count["n"] += 1
        if call_count["n"] == 1:
            return _fabricated_optimized()
        return _clean_optimized()
    async def fake_validate(opt, _orig):
        if "Kubernetes" in opt.skills:
            return _fabricated_evidence()
        return _clean_evidence()
    _patch_all(monkeypatch, optimize_fn=fake_optimize, validate_fn=fake_validate)
    result = _run(_base_state())
    assert result["status"] == "optimized"
    assert result.get("error") is None
    assert result["retry_count"] == 2
    assert result["evidence_report"].passed is True
    assert call_count["n"] == 2
def test_graph_gives_up_after_max_retries(monkeypatch):
    """
    Optimizer always fabricates. With max_retries=2:
      attempt 1 (retry_count=1) -> fail -> retry
      attempt 2 (retry_count=2) -> fail -> retry
      attempt 3 (retry_count=3) -> fail -> stop (3 > 2)
    So we expect exactly 3 optimize calls and retry_count=3.
    """
    call_count = {"n": 0}
    async def fake_optimize(**_kwargs):
        call_count["n"] += 1
        return _fabricated_optimized()
    async def fake_validate(_opt, _orig):
        return _fabricated_evidence()
    _patch_all(monkeypatch, optimize_fn=fake_optimize, validate_fn=fake_validate)
    state = _base_state()
    state["max_retries"] = 2
    result = _run(state)
    # max_retries=2 means 1 initial + 2 retries = 3 total attempts
    assert result["retry_count"] == 3
    assert result["evidence_report"].passed is False
    assert result["evidence_report"].unsupported == 2
    assert call_count["n"] == 3