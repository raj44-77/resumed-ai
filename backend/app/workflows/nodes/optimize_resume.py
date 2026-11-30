"""
optimize_resume node.
Calls the evidence-constrained optimizer prompt. On retry, passes
the previous violations as feedback so the LLM can correct them.
"""
from __future__ import annotations
from app.prompts.optimize_resume import optimize_resume
from app.workflows.state import ResumedAIState
async def optimize_resume_node(state: ResumedAIState) -> ResumedAIState:
    resume = state.get("structured_resume")
    jd = state.get("jd_requirements")
    report = state.get("match_report")
    if resume is None or jd is None or report is None:
        return {
            "status": "failed",
            "error": (
                "optimize_resume: missing structured_resume, "
                "jd_requirements, or match_report"
            ),
        }
    retry_count = state.get("retry_count", 0)
    violations = state.get("evidence_violations") or []
    try:
        optimized = await optimize_resume(
            resume=resume,
            jd=jd,
            report=report,
            violations=violations if retry_count > 0 else None,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "error": f"optimize_resume failed: {exc}",
        }
    return {
        "optimized_resume": optimized,
        "retry_count": retry_count + 1,
        "status": "optimizing",
    }