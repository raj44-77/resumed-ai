"""
Deterministic hybrid scorer.
Given a StructuredResume and JDRequirements, produce a MatchReport.
No LLM calls. No randomness. Same inputs -> same output, always.
ADR-006: the LLM never invents the score. It extracts structured data;
this module computes the number with deterministic Python.
"""
from __future__ import annotations
from pydantic import BaseModel, Field
from app.core.config import settings
from app.schemas.jd import JDRequirements
from app.schemas.resume import StructuredResume
# ---------------------------------------------------------------------------
# Report models
# ---------------------------------------------------------------------------
class ScoreBreakdown(BaseModel):
    """The four sub-scores and their weights."""
    exact_match: float = Field(..., ge=0.0, le=1.0)
    semantic_match: float = Field(..., ge=0.0, le=1.0)
    experience_alignment: float = Field(..., ge=0.0, le=1.0)
    keyword_density: float = Field(..., ge=0.0, le=1.0)
    w_exact: float
    w_semantic: float
    w_experience: float
    w_keywords: float
class MatchReport(BaseModel):
    """Full analysis report returned to the client."""
    overall_score: int = Field(..., ge=0, le=100)
    breakdown: ScoreBreakdown
    matched_skills: list[str]
    missing_skills: list[str]
    extra_skills: list[str]
    strengths: list[str]
    weaknesses: list[str]
    recommendations: list[str]
# ---------------------------------------------------------------------------
# Scorer
# ---------------------------------------------------------------------------
def _norm(s: str) -> str:
    return s.strip().lower()
def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = _norm(item)
        if key and key not in seen:
            seen.add(key)
            out.append(item)
    return out
def _exact_match(
    resume_skills: list[str], required_skills: list[str]
) -> tuple[float, list[str], list[str]]:
    """Return (score, matched, missing). Case-insensitive exact match."""
    resume_norm = {_norm(s) for s in resume_skills}
    matched: list[str] = []
    missing: list[str] = []
    for req in required_skills:
        if _norm(req) in resume_norm:
            matched.append(req)
        else:
            missing.append(req)
    if not required_skills:
        return 1.0, matched, missing
    return len(matched) / len(required_skills), matched, missing
def _semantic_match(
    resume_skills: list[str], required_skills: list[str]
) -> float:
    """
    v1: token-overlap heuristic. For each required skill not exactly
    matched, check if any resume skill shares a significant token.
    This is deterministic and testable. Embeddings come later.
    """
    if not required_skills:
        return 1.0
    resume_tokens: set[str] = set()
    for s in resume_skills:
        resume_tokens.update(t for t in _norm(s).split() if t)
    hits = 0
    for req in required_skills:
        req_tokens = {t for t in _norm(req).split() if t}
        if req_tokens and req_tokens & resume_tokens:
            hits += 1
    return hits / len(required_skills)
def _experience_alignment(
    resume: StructuredResume, jd: JDRequirements
) -> float:
    """
    v1: binary check - if JD requires N years and resume has at least
    one experience entry, score 1.0 (we don't yet compute total years
    from free-text dates). If JD requires nothing, score 1.0.
    """
    if jd.required_experience_years is None:
        return 1.0
    if jd.required_experience_years == 0:
        return 1.0
    # Resume has any experience? Then we give credit; proper year-parsing
    # comes in a later iteration.
    return 1.0 if resume.experience else 0.0
def _keyword_density(
    resume: StructuredResume, jd: JDRequirements
) -> float:
    """
    Fraction of JD skills (required + preferred) that appear anywhere
    in the resume's skills list, case-insensitive.
    """
    all_jd_skills = _dedupe(jd.required_skills + jd.preferred_skills)
    if not all_jd_skills:
        return 1.0
    resume_norm = {_norm(s) for s in resume.skills}
    hits = sum(1 for s in all_jd_skills if _norm(s) in resume_norm)
    return hits / len(all_jd_skills)
def score(
    resume: StructuredResume, jd: JDRequirements
) -> MatchReport:
    """Compute the MatchReport. Deterministic. No LLM."""
    exact, matched, missing = _exact_match(
        resume.skills, jd.required_skills
    )
    semantic = _semantic_match(resume.skills, jd.required_skills)
    experience = _experience_alignment(resume, jd)
    keywords = _keyword_density(resume, jd)
    overall = (
        settings.score_w_exact * exact
        + settings.score_w_semantic * semantic
        + settings.score_w_experience * experience
        + settings.score_w_keywords * keywords
    )
    overall_int = max(0, min(100, round(overall * 100)))
    # Extra skills: resume skills not in required OR preferred
    jd_all = {_norm(s) for s in jd.required_skills + jd.preferred_skills}
    extra = [s for s in resume.skills if _norm(s) not in jd_all]
    # Strengths / weaknesses / recommendations (rule-based v1)
    strengths: list[str] = []
    weaknesses: list[str] = []
    recommendations: list[str] = []
    if matched:
        strengths.append(
            f"Matches {len(matched)} required skill(s): "
            + ", ".join(matched)
        )
    if experience >= 1.0 and jd.required_experience_years:
        strengths.append(
            f"Meets {jd.required_experience_years}+ years experience bar"
        )
    if keywords >= 0.7:
        strengths.append("Strong overall keyword coverage")
    if missing:
        weaknesses.append(
            f"Missing {len(missing)} required skill(s): "
            + ", ".join(missing)
        )
        recommendations.append(
            "Consider adding projects or experience that demonstrate: "
            + ", ".join(missing)
        )
    if experience < 1.0:
        weaknesses.append(
            f"JD asks for {jd.required_experience_years}+ years; "
            "no relevant experience entries found"
        )
    if keywords < 0.5:
        weaknesses.append("Low keyword coverage vs. job description")
        recommendations.append(
            "Incorporate more JD keywords naturally into experience bullets"
        )
    if not strengths:
        strengths.append("Baseline profile - optimization will help")
    return MatchReport(
        overall_score=overall_int,
        breakdown=ScoreBreakdown(
            exact_match=exact,
            semantic_match=semantic,
            experience_alignment=experience,
            keyword_density=keywords,
            w_exact=settings.score_w_exact,
            w_semantic=settings.score_w_semantic,
            w_experience=settings.score_w_experience,
            w_keywords=settings.score_w_keywords,
        ),
        matched_skills=matched,
        missing_skills=missing,
        extra_skills=extra,
        strengths=strengths,
        weaknesses=weaknesses,
        recommendations=recommendations,
    )