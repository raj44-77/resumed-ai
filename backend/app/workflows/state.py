"""
LangGraph state.
"""
from __future__ import annotations
from typing import Any, Literal, TypedDict
from app.schemas.jd import JDRequirements
from app.schemas.optimize import EvidenceReport, OptimizedResume
from app.schemas.resume import StructuredResume
from app.services.scoring import MatchReport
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
    "pending",
    "analyzed",
    "optimizing",
    "optimized",
    "generated",
    "failed",
]
class ResumedAIState(TypedDict, total=False):
    raw_resume_text: str
    raw_jd_text: str
    links: list[dict[str, str]]
    structured_resume: StructuredResume
    jd_requirements: JDRequirements
    match_report: MatchReport
    optimized_resume: OptimizedResume
    evidence_report: EvidenceReport
    evidence_violations: list[str]
    score_delta: int
    generated_file_path: str
    generated_file_format: str
    retry_count: int
    max_retries: int
    status: WorkflowStatus
    error: str | None
    meta: dict[str, Any]