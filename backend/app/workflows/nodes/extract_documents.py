"""
extract_documents node.
Validates and normalizes the raw texts already present in state.
In the API flow, upload already extracted text from the file; this
node ensures the state is well-formed before the LLM pipeline runs.
If either text is empty, sets status='failed' and error so the
graph can short-circuit.
"""
from __future__ import annotations
from app.workflows.state import ResumedAIState
_MIN_CHARS = 20
async def extract_documents_node(state: ResumedAIState) -> ResumedAIState:
    """Normalize raw texts; fail fast if either is empty."""
    resume = (state.get("raw_resume_text") or "").strip()
    jd = (state.get("raw_jd_text") or "").strip()
    updates: ResumedAIState = {}
    if len(resume) < _MIN_CHARS:
        updates["status"] = "failed"
        updates["error"] = (
            f"Resume text too short ({len(resume)} chars); minimum {_MIN_CHARS}"
        )
        return updates
    if len(jd) < _MIN_CHARS:
        updates["status"] = "failed"
        updates["error"] = (
            f"JD text too short ({len(jd)} chars); minimum {_MIN_CHARS}"
        )
        return updates
    updates["raw_resume_text"] = resume
    updates["raw_jd_text"] = jd
    updates["status"] = "pending"
    updates["retry_count"] = 0
    updates["max_retries"] = state.get("max_retries", 2)
    return updates