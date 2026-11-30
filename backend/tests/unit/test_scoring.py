"""
Unit tests for the deterministic scorer.
These tests assert EXACT expected values. No LLM calls. No mocks
of the scorer itself. The scorer is pure Python and must produce
the same output for the same input, always.
"""
import pytest
from app.schemas.jd import JDRequirements
from app.schemas.resume import (
    ContactInfo,
    EducationEntry,
    ExperienceEntry,
    StructuredResume,
)
from app.services.scoring import (
    _exact_match,
    _experience_alignment,
    _keyword_density,
    _semantic_match,
    score,
)
pytestmark = pytest.mark.unit
# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
def _resume(
    skills: list[str] | None = None,
    experience: list[ExperienceEntry] | None = None,
) -> StructuredResume:
    return StructuredResume(
        contact=ContactInfo(full_name="Test User"),
        skills=skills or [],
        experience=experience or [],
        education=[],
    )
def _jd(
    required: list[str] | None = None,
    preferred: list[str] | None = None,
    years: int | None = None,
) -> JDRequirements:
    return JDRequirements(
        role_title="Test Role",
        required_skills=required or [],
        preferred_skills=preferred or [],
        required_experience_years=years,
    )
# ---------------------------------------------------------------------------
# _exact_match
# ---------------------------------------------------------------------------
def test_exact_match_all_present():
    score_, matched, missing = _exact_match(
        ["Python", "FastAPI"], ["Python", "FastAPI"]
    )
    assert score_ == 1.0
    assert matched == ["Python", "FastAPI"]
    assert missing == []
def test_exact_match_partial():
    score_, matched, missing = _exact_match(
        ["Python"], ["Python", "FastAPI"]
    )
    assert score_ == 0.5
    assert matched == ["Python"]
    assert missing == ["FastAPI"]
def test_exact_match_none():
    score_, matched, missing = _exact_match(
        ["Java"], ["Python", "FastAPI"]
    )
    assert score_ == 0.0
    assert matched == []
    assert missing == ["Python", "FastAPI"]
def test_exact_match_case_insensitive():
    score_, matched, _ = _exact_match(["python"], ["Python"])
    assert score_ == 1.0
    assert matched == ["Python"]
def test_exact_match_empty_required():
    score_, _, _ = _exact_match(["Python"], [])
    assert score_ == 1.0
# ---------------------------------------------------------------------------
# _semantic_match (token overlap heuristic)
# ---------------------------------------------------------------------------
def test_semantic_match_exact_overlap():
    # Both share the token "sql"
    s = _semantic_match(["SQL"], ["SQL Database"])
    assert s == 1.0
def test_semantic_match_partial_tokens():
    # "REST APIs" vs "REST" -> shares "rest"
    s = _semantic_match(["REST"], ["REST APIs"])
    assert s == 1.0  # one required, one hit
def test_semantic_match_no_overlap():
    s = _semantic_match(["Java"], ["Python"])
    assert s == 0.0
def test_semantic_match_empty_required():
    assert _semantic_match(["Python"], []) == 1.0
# ---------------------------------------------------------------------------
# _experience_alignment
# ---------------------------------------------------------------------------
def test_experience_alignment_no_requirement():
    r = _resume()
    jd = _jd(years=None)
    assert _experience_alignment(r, jd) == 1.0
def test_experience_alignment_zero_requirement():
    r = _resume()
    jd = _jd(years=0)
    assert _experience_alignment(r, jd) == 1.0
def test_experience_alignment_with_experience():
    r = _resume(experience=[ExperienceEntry(title="Engineer")])
    jd = _jd(years=3)
    assert _experience_alignment(r, jd) == 1.0
def test_experience_alignment_no_experience():
    r = _resume()
    jd = _jd(years=3)
    assert _experience_alignment(r, jd) == 0.0
# ---------------------------------------------------------------------------
# _keyword_density
# ---------------------------------------------------------------------------
def test_keyword_density_all_present():
    r = _resume(skills=["Python", "FastAPI", "PostgreSQL"])
    jd = _jd(required=["Python", "FastAPI"], preferred=["PostgreSQL"])
    assert _keyword_density(r, jd) == 1.0
def test_keyword_density_partial():
    r = _resume(skills=["Python"])
    jd = _jd(required=["Python", "FastAPI"], preferred=["PostgreSQL"])
    # 1 of 3 -> 1/3
    assert abs(_keyword_density(r, jd) - (1 / 3)) < 1e-9
def test_keyword_density_none():
    r = _resume(skills=["Java"])
    jd = _jd(required=["Python", "FastAPI"])
    assert _keyword_density(r, jd) == 0.0
def test_keyword_density_empty_jd():
    r = _resume(skills=["Python"])
    jd = _jd()
    assert _keyword_density(r, jd) == 1.0
# ---------------------------------------------------------------------------
# score() - full weighted sum
# ---------------------------------------------------------------------------
def test_score_all_perfect():
    r = _resume(
        skills=["Python", "FastAPI", "PostgreSQL"],
        experience=[ExperienceEntry(title="Engineer")],
    )
    jd = _jd(
        required=["Python", "FastAPI"],
        preferred=["PostgreSQL"],
        years=3,
    )
    report = score(r, jd)
    assert report.overall_score == 100
    assert report.breakdown.exact_match == 1.0
    assert report.breakdown.semantic_match == 1.0
    assert report.breakdown.experience_alignment == 1.0
    assert report.breakdown.keyword_density == 1.0
def test_score_nothing_matched():
    r = _resume(skills=["Java"], experience=[])
    jd = _jd(required=["Python", "FastAPI"], years=3)
    report = score(r, jd)
    # exact=0, semantic=0, exp=0, kw=0 -> 0
    assert report.overall_score == 0
    assert "missing" not in " ".join(report.strengths).lower()
def test_score_weights_used_correctly():
    # All sub-scores are known. Compute expected overall by hand.
    # exact=0.5, semantic=1.0, exp=1.0, kw=0.5
    r = _resume(
        skills=["Python", "REST"],
        experience=[ExperienceEntry(title="Engineer")],
    )
    jd = _jd(required=["Python", "FastAPI"], preferred=[], years=3)
    # _exact_match -> matched=['Python'], missing=['FastAPI'] -> 0.5
    # _semantic_match -> 'python' matches python (exact) + fastapi vs python/rest
    #   -> token overlap: 'fastapi' has no overlap with python/rest
    #   -> 'python' has overlap. 1/2 = 0.5
    # Wait - semantic uses resume_tokens as a union set.
    # resume_tokens = {'python', 'rest'}
    # required: 'python' -> {'python'} -> hit; 'fastapi' -> {'fastapi'} -> miss
    # -> 1/2 = 0.5
    # _experience -> 1.0
    # _keyword_density -> JD skills = ['Python','FastAPI'] (2)
    #   resume has 'Python' but not 'FastAPI' -> 1/2 = 0.5
    # weighted: 0.4*0.5 + 0.3*0.5 + 0.2*1.0 + 0.1*0.5
    #         = 0.20 + 0.15 + 0.20 + 0.05 = 0.60
    # overall_score = round(0.60 * 100) = 60
    report = score(r, jd)
    assert report.overall_score == 60
    assert report.breakdown.exact_match == 0.5
    assert report.breakdown.semantic_match == 0.5
    assert report.breakdown.experience_alignment == 1.0
    assert report.breakdown.keyword_density == 0.5
def test_score_deterministic_across_calls():
    r = _resume(skills=["Python", "FastAPI"])
    jd = _jd(required=["Python"], years=2)
    a = score(r, jd)
    b = score(r, jd)
    assert a.overall_score == b.overall_score
    assert a.breakdown == b.breakdown
def test_score_matched_and_missing_skills_populated():
    r = _resume(skills=["Python"])
    jd = _jd(required=["Python", "FastAPI"])
    report = score(r, jd)
    assert report.matched_skills == ["Python"]
    assert report.missing_skills == ["FastAPI"]
def test_score_extra_skills_populated():
    r = _resume(skills=["Python", "Java", "Rust"])
    jd = _jd(required=["Python"])
    report = score(r, jd)
    assert set(report.extra_skills) == {"Java", "Rust"}