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
# How many optimize -> validate cycles before giving up.
_DEFAULT_MAX_RETRIES = 2
def _should_retry(state: ResumedAIState) -> str:
    """
    Conditional edge after validate_evidence.
    Returns:
        "optimize_resume" - if validation failed AND retry budget remains
        "end"             - if validation passed OR retries exhausted
    """
    if state.get("status") == "failed":
        return "end"
    report = state.get("evidence_report")
    if report is not None and report.passed:
        return "end"
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", _DEFAULT_MAX_RETRIES)
    if retry_count < max_retries:
        return "optimize_resume"
    return "end"
def build_analysis_graph():
    """
    Backwards-compatible alias - returns the full graph.
    Older code and tests call this name. New code should use
    build_workflow() for clarity.
    """
    return build_workflow()
def build_workflow():
    """
    Build and compile the full Resumed AI workflow.
    Returns a compiled graph ready for .ainvoke(state).
    """
    graph = StateGraph(ResumedAIState)
    # ---- Register nodes ----
    graph.add_node(NODE_EXTRACT, extract_documents_node)
    graph.add_node(NODE_STRUCTURE_RESUME, structure_resume_node)
    graph.add_node(NODE_ANALYZE_JD, analyze_jd_node)
    graph.add_node(NODE_MATCH_AND_SCORE, match_and_score_node)
    graph.add_node(NODE_OPTIMIZE, optimize_resume_node)
    graph.add_node(NODE_VALIDATE_EVIDENCE, validate_evidence_node)
    # ---- Linear edges through analysis ----
    graph.add_edge(START, NODE_EXTRACT)
    graph.add_edge(NODE_EXTRACT, NODE_STRUCTURE_RESUME)
    graph.add_edge(NODE_STRUCTURE_RESUME, NODE_ANALYZE_JD)
    graph.add_edge(NODE_ANALYZE_JD, NODE_MATCH_AND_SCORE)
    graph.add_edge(NODE_MATCH_AND_SCORE, NODE_OPTIMIZE)
    graph.add_edge(NODE_OPTIMIZE, NODE_VALIDATE_EVIDENCE)
    # ---- Conditional retry loop ----
    graph.add_conditional_edges(
        NODE_VALIDATE_EVIDENCE,
        _should_retry,
        {
            "optimize_resume": NODE_OPTIMIZE,
            "end": END,
        },
    )
    return graph.compile()