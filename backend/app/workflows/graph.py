"""
LangGraph workflow assembly for Resumed AI.
This module defines the graph topology. Nodes are imported from
pp.workflows.nodes.* and wired together here.
In M3a, all node bodies are stubs; the topology is the deliverable.
In M3b/M3c, the node bodies are filled in and the conditional edges
(optimize/validate/retry) are added.
"""
from __future__ import annotations
from langgraph.graph import END, START, StateGraph
from app.workflows.nodes.analyze_jd import analyze_jd_node
from app.workflows.nodes.extract_documents import extract_documents_node
from app.workflows.nodes.match_and_score import match_and_score_node
from app.workflows.nodes.structure_resume import structure_resume_node
from app.workflows.state import (
    NODE_ANALYZE_JD,
    NODE_EXTRACT,
    NODE_MATCH_AND_SCORE,
    NODE_STRUCTURE_RESUME,
    ResumedAIState,
)
def build_analysis_graph():
    """
    Build the analysis-only graph (M3a scope).
    Flow:
        START -> extract_documents -> structure_resume
              -> analyze_jd -> match_and_score -> END
    Returns a compiled graph ready for .ainvoke(state).
    """
    graph = StateGraph(ResumedAIState)
    graph.add_node(NODE_EXTRACT, extract_documents_node)
    graph.add_node(NODE_STRUCTURE_RESUME, structure_resume_node)
    graph.add_node(NODE_ANALYZE_JD, analyze_jd_node)
    graph.add_node(NODE_MATCH_AND_SCORE, match_and_score_node)
    graph.add_edge(START, NODE_EXTRACT)
    graph.add_edge(NODE_EXTRACT, NODE_STRUCTURE_RESUME)
    graph.add_edge(NODE_STRUCTURE_RESUME, NODE_ANALYZE_JD)
    graph.add_edge(NODE_ANALYZE_JD, NODE_MATCH_AND_SCORE)
    graph.add_edge(NODE_MATCH_AND_SCORE, END)
    return graph.compile()