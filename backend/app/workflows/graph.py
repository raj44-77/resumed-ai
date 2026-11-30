"""
LangGraph workflow assembly for Resumed AI.
This module defines the FULL pipeline:
    START -> extract_documents -> structure_resume -> analyze_jd
          -> match_and_score -> optimize_resume -> validate_evidence
          -> [conditional: pass?]
              - pass  -> END
              - fail  -> back to optimize_resume (up to max_retries)
The retry loop is the heart of the "no fabrication" guarantee: if
the validator flags any unsupported claim, the graph re-optimizes
with those violations as feedback, until either the output is clean
or the retry budget is exhausted.
Semantics of max_retries:
    max_retries = N means "up to N retries AFTER the initial attempt",
    so total optimize_resume calls = N + 1.
    - N=0: 1 attempt, no retries (terminates on first failure)
    - N=1: 1 attempt + 1 retry = 2 total
    - N=2: 1 attempt + 2 retries = 3 total
"""
from __future__ import annotations
from langgraph.graph import END, START, StateGraph
from app.workflows.nodes.analyze_jd import analyze_jd_node
from app.workflows.nodes.extract_documents import extract_documents_node
from app.workflows.nodes.match_and_score import match_and_score_node
from app.workflows.nodes.optimize_resume import optimize_resume_node
from app.workflows.nodes.structure_resume import structure_resume_node
from app.workflows.nodes.validate_evidence import validate_evidence_node
from app.workflows.state import (
    NODE_ANALYZE_JD,
    NODE_EXTRACT,
    NODE_MATCH_AND_SCORE,
    NODE_OPTIMIZE,
    NODE_STRUCTURE_RESUME,
    NODE_VALIDATE_EVIDENCE,
    ResumedAIState,
)
_DEFAULT_MAX_RETRIES = 2
def _should_retry(state: ResumedAIState) -> str:
    """
    Conditional edge after validate_evidence.
    Semantics:
        retry_count after the first optimize call is 1.
        If we allowed max_retries=2 retries, we permit retry_count
        up to and including 2 more attempts. So we stop when
        retry_count > max_retries.
    Returns:
        "optimize_resume" - retries remain
        "end"             - pass, failed, or retries exhausted
    """
    if state.get("status") == "failed":
        return "end"
    report = state.get("evidence_report")
    if report is not None and report.passed:
        return "end"
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", _DEFAULT_MAX_RETRIES)
    # retry_count counts attempts. max_retries is the retry budget AFTER
    # the first attempt. So total attempts = max_retries + 1.
    if retry_count <= max_retries:
        return "optimize_resume"
    return "end"
def build_analysis_graph():
    """Backwards-compatible alias for build_workflow()."""
    return build_workflow()
def build_workflow():
    """Build and compile the full Resumed AI workflow."""
    graph = StateGraph(ResumedAIState)
    graph.add_node(NODE_EXTRACT, extract_documents_node)
    graph.add_node(NODE_STRUCTURE_RESUME, structure_resume_node)
    graph.add_node(NODE_ANALYZE_JD, analyze_jd_node)
    graph.add_node(NODE_MATCH_AND_SCORE, match_and_score_node)
    graph.add_node(NODE_OPTIMIZE, optimize_resume_node)
    graph.add_node(NODE_VALIDATE_EVIDENCE, validate_evidence_node)
    graph.add_edge(START, NODE_EXTRACT)
    graph.add_edge(NODE_EXTRACT, NODE_STRUCTURE_RESUME)
    graph.add_edge(NODE_STRUCTURE_RESUME, NODE_ANALYZE_JD)
    graph.add_edge(NODE_ANALYZE_JD, NODE_MATCH_AND_SCORE)
    graph.add_edge(NODE_MATCH_AND_SCORE, NODE_OPTIMIZE)
    graph.add_edge(NODE_OPTIMIZE, NODE_VALIDATE_EVIDENCE)
    graph.add_conditional_edges(
        NODE_VALIDATE_EVIDENCE,
        _should_retry,
        {
            "optimize_resume": NODE_OPTIMIZE,
            "end": END,
        },
    )
    return graph.compile()