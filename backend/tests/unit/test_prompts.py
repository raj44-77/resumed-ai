"""
Tests for prompt templates and chain assembly.
These do NOT call the real LLM. They verify:
  - Prompt contains the evidence-only constraints
  - Chain assembly wires the LLM with structured output correctly
"""
from unittest.mock import MagicMock
import pytest
from app.prompts import structure_resume as sr_module
pytestmark = pytest.mark.unit
def test_system_prompt_contains_no_invention_rule():
    """System prompt must forbid hallucination explicitly."""
    text = sr_module.SYSTEM_PROMPT.lower()
    assert "never invent" in text
    assert "hallucinate" in text
def test_system_prompt_requires_empty_when_missing():
    """System prompt must instruct empty value for missing fields."""
    text = sr_module.SYSTEM_PROMPT.lower()
    assert "empty string" in text
    assert "empty list" in text
def test_human_prompt_has_resume_placeholder():
    """The human prompt must include the {resume_text} placeholder."""
    template_str = sr_module.HUMAN_PROMPT
    assert "{resume_text}" in template_str
def test_build_chain_calls_structured_output(monkeypatch):
    """build_chain() must call llm.with_structured_output(StructuredResume)."""
    fake_llm = MagicMock(name="fake_llm")
    fake_structured = MagicMock(name="fake_structured")
    fake_llm.with_structured_output.return_value = fake_structured
    monkeypatch.setattr(sr_module, "get_llm", lambda: fake_llm)
    chain = sr_module.build_chain()
    # The chain is PROMPT | structured_llm. Confirm the right LLM method
    # was called with the right schema.
    fake_llm.with_structured_output.assert_called_once()
    from app.schemas.resume import StructuredResume
    args, _ = fake_llm.with_structured_output.call_args
    assert args[0] is StructuredResume
    assert chain is not None