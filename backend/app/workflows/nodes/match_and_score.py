"""
match_and_score node.
Calls the deterministic scorer to produce a MatchReport from the
structured resume and JD requirements. No LLM.
"""
from __future__ import annotations
from app.services.scoring import score
from app.workflows.state import ResumedAIState
async def match_and_score_node(state: ResumedAIState) -> ResumedAIState:
    resume = state.get("structured_resume")
    jd = state.get("jd_requirements")
    if resume is None or jd is None:
        return {
            "status": "failed",
            "error": "match_and_score: missing structured_resume or jd_requirements",
        }
    try:
        report = score(resume, jd)
    except Exception as exc:
        return {
            "status": "failed",
            "error": f"match_and_score failed: {exc}",
        }
    return {
        "match_report": report,
        "status": "analyzed",
    }