"""
analyze_jd node.
Calls the LLM prompt to convert raw JD text into JDRequirements.
"""
from __future__ import annotations
from app.prompts.analyze_jd import analyze_jd
from app.workflows.state import ResumedAIState
async def analyze_jd_node(state: ResumedAIState) -> ResumedAIState:
    text = state.get("raw_jd_text", "").strip()
    if not text:
        return {
            "status": "failed",
            "error": "analyze_jd: raw_jd_text is empty",
        }
    try:
        jd = await analyze_jd(text)
    except Exception as exc:
        return {
            "status": "failed",
            "error": f"analyze_jd failed: {exc}",
        }
    return {
        "jd_requirements": jd,
        "status": "pending",
    }