"""Stub: extract_documents node.
M3b will fill this in with text-extraction logic. For now it passes
through the state unchanged so the graph can be assembled and run.
"""
from app.workflows.state import ResumedAIState
async def extract_documents_node(state: ResumedAIState) -> ResumedAIState:
    return {}