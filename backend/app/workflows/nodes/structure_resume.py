"""
structure_resume node.
Calls the LLM prompt to convert raw resume text into a
StructuredResume Pydantic object and stores it in state.
"""
from __future__ import annotations
from app.prompts.structure_resume import structure_resume
from app.workflows.state import ResumedAIState
async def structure_resume_node(state: ResumedAIState) -> ResumedAIState:
    text = state.get("raw_resume_text", "").strip()
    if not text:
        return {
            "status": "failed",
            "error": "structure_resume: raw_resume_text is empty",
        }
    try:
        structured = await structure_resume(text)
    except Exception as exc:
        return {
            "status": "failed",
            "error": f"structure_resume failed: {exc}",
        }
    return {
        "structured_resume": structured,
        "status": "pending",
    }