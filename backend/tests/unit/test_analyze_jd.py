"""
Tests for the JD-analysis prompt and chain.
Same pattern as test_prompts.py - verify prompt content and chain
wiring. No real LLM calls.
"""
from unittest.mock import MagicMock
import pytest
from app.prompts import analyze_jd as jd_module
from app.schemas.jd import JDRequirements
pytestmark = pytest.mark.unit
def _normalized(text: str) -> str:
    """Collapse whitespace so assertions ignore line-wrapping."""
    return " ".join(text.split())
def test_system_prompt_forbids_invention():
    text = _normalized(jd_module.SYSTEM_PROMPT.lower())
    assert "never invent" in text
    assert "hallucinate" in text
def test_system_prompt_warns_about_experience_inference():
    """Prompt must forbid inferring years from the role title."""
    text = _normalized(jd_module.SYSTEM_PROMPT.lower())
    assert "do not infer from the role title" in text
def test_human_prompt_has_jd_placeholder():
    assert "{jd_text}" in jd_module.HUMAN_PROMPT
def test_build_chain_uses_jd_requirements_schema(monkeypatch):
    fake_llm = MagicMock(name="fake_llm")
    fake_structured = MagicMock(name="fake_structured")
    fake_llm.with_structured_output.return_value = fake_structured
    monkeypatch.setattr(jd_module, "get_llm", lambda: fake_llm)
    chain = jd_module.build_chain()
    fake_llm.with_structured_output.assert_called_once()
    args, _ = fake_llm.with_structured_output.call_args
    assert args[0] is JDRequirements
    assert chain is not None