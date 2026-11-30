"""
LangGraph state for the Resumed AI workflow.
ResumedAIState is a TypedDict that flows between nodes. Each node
receives the full state and returns a partial dict of updates.
LangGraph merges the partial dict into the state using the reducer
defined for each key (default: replace).
"""
from __future__ import annotations
from typing import Any, Literal, TypedDict
from app.schemas.jd import JDRequirements
from app.schemas.resume import StructuredResume
from app.services.scoring import MatchReport
# Node names - single source of truth so graph.py and tests agree.
NODE_EXTRACT = "extract_documents"
NODE_STRUCTURE_RESUME = "structure_resume"
NODE_ANALYZE_JD = "analyze_jd"
NODE_MATCH_AND_SCORE = "match_and_score"
NODE_OPTIMIZE = "optimize_resume"
NODE_VALIDATE_EVIDENCE = "validate_evidence"
NODE_GENERATE = "generate_document"
NODE_REANALYZE = "reanalyze"
NODE_FAIL = "fail"
WorkflowStatus = Literal[
    "pending",        # just started
    "analyzed",       # scored, waiting for user approval (M3 human-in-loop)
    "optimizing",     # currently running optimize -> validate loop
    "optimized",      # optimized and validated
    "generated",      # final document produced
    "failed",         # terminal failure
]
class ResumedAIState(TypedDict, total=False):
    """Shared state for the LangGraph workflow.
    All fields are optional (	otal=False) so nodes can return partial
    updates without having to fill in unrelated keys.
    """
    # ---- Inputs ----
    raw_resume_text: str
    raw_jd_text: str
    # ---- Intermediate ----
    structured_resume: StructuredResume
    jd_requirements: JDRequirements
    # ---- Outputs ----
    match_report: MatchReport
    optimized_resume_text: str
    evidence_violations: list[str]
    score_delta: int
    # ---- Control flow ----
    retry_count: int
    max_retries: int
    status: WorkflowStatus
    error: str | None
    # ---- Free-form metadata (timing, model info, etc.) ----
    meta: dict[str, Any]