"""
Tests for the structure_resume prompt.
"""
from unittest.mock import MagicMock
import pytest
from app.prompts import structure_resume as sr_module
pytestmark = pytest.mark.unit
def _normalized(text: str) -> str:
    return " ".join(text.split())
def test_system_prompt_contains_no_invention_rule():
    text = _normalized(sr_module.SYSTEM_PROMPT.lower())
    assert "never invent" in text
    assert "hallucinate" in text
def test_system_prompt_requires_empty_when_missing():
    text = _normalized(sr_module.SYSTEM_PROMPT.lower())
    assert "leave it empty" in text
def test_human_prompt_has_resume_placeholder():
    assert "{resume_text}" in sr_module.HUMAN_PROMPT
def test_human_prompt_has_links_placeholder():
    assert "{links_section}" in sr_module.HUMAN_PROMPT
def test_build_chain_calls_structured_output(monkeypatch):
    fake_llm = MagicMock(name="fake_llm")
    fake_structured = MagicMock(name="fake_structured")
    fake_llm.with_structured_output.return_value = fake_structured
    monkeypatch.setattr(sr_module, "get_llm", lambda: fake_llm)
    chain = sr_module.build_chain()
    fake_llm.with_structured_output.assert_called_once()
    from app.schemas.resume import StructuredResume
    args, _ = fake_llm.with_structured_output.call_args
    assert args[0] is StructuredResume
    assert chain is not None
def test_links_section_empty():
    out = sr_module._links_section(None)
    assert "none detected" in out.lower()
def test_links_section_with_links():
    links = [
        {"url": "https://github.com/x/y", "text": "GitHub", "page": "1"},
        {"url": "https://demo.com", "text": "Live Demo", "page": "1"},
    ]
    out = sr_module._links_section(links)
    assert "https://github.com/x/y" in out
    assert "GitHub" in out
    assert "Live Demo" in out