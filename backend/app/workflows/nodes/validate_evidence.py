"""
validate_evidence node.
Runs the strict evidence validator on the optimized resume.
Stores the EvidenceReport and exposes violations for the retry edge.
On pass: sets status='optimized', clears violations.
On fail: keeps violations in state so optimize_resume can read them.
"""
from __future__ import annotations
from app.prompts.validate_evidence import validate_evidence
from app.workflows.state import ResumedAIState
async def validate_evidence_node(state: ResumedAIState) -> ResumedAIState:
    optimized = state.get("optimized_resume")
    original_text = state.get("raw_resume_text", "")
    if optimized is None or not original_text:
        return {
            "status": "failed",
            "error": (
                "validate_evidence: missing optimized_resume or raw_resume_text"
            ),
        }
    try:
        report = await validate_evidence(optimized, original_text)
    except Exception as exc:
        return {
            "status": "failed",
            "error": f"validate_evidence failed: {exc}",
        }
    if report.passed:
        return {
            "evidence_report": report,
            "evidence_violations": [],
            "status": "optimized",
        }
    return {
        "evidence_report": report,
        "evidence_violations": report.violations,
        "status": "optimizing",
    }