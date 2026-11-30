"""
Tests for the optimize_resume prompt structure.
These verify the prompt contains the hard rules that prevent
fabrication. No LLM calls.
"""
from unittest.mock import MagicMock
import pytest
from app.prompts import optimize_resume as opt_module
from app.schemas.optimize import OptimizedResume
pytestmark = pytest.mark.unit
def _normalized(text: str) -> str:
    return " ".join(text.split())
def test_system_prompt_forbids_invented_skills():
    text = _normalized(opt_module.SYSTEM_PROMPT.lower())
    assert "never add a skill" in text
def test_system_prompt_forbids_changed_dates():
    text = _normalized(opt_module.SYSTEM_PROMPT.lower())
    assert "never change dates" in text
def test_system_prompt_forbids_invented_metrics():
    text = _normalized(opt_module.SYSTEM_PROMPT.lower())
    assert "never invent numeric achievements" in text
def test_system_prompt_forbids_changed_identity():
    text = _normalized(opt_module.SYSTEM_PROMPT.lower())
    assert "never change the candidate's name" in text
def test_system_prompt_has_omit_when_unsure():
    text = _normalized(opt_module.SYSTEM_PROMPT.lower())
    assert "if you are unsure" in text
    assert "omit" in text
def test_human_prompt_has_all_placeholders():
    t = opt_module.HUMAN_PROMPT
    assert "{resume_json}" in t
    assert "{jd_json}" in t
    assert "{score}" in t
    assert "{matched}" in t
    assert "{missing}" in t
    assert "{feedback_section}" in t
def test_feedback_first_attempt():
    out = opt_module._feedback_section(None)
    assert "previous attempt: none" in out.lower()
    assert "first attempt" in out.lower()
def test_feedback_with_violations():
    out = opt_module._feedback_section(
        ["Kubernetes (at skills[3])", "AWS (at skills[4])"]
    )
    assert "rejected" in out.lower()
    assert "kubernetes" in out.lower()
    assert "aws" in out.lower()
    assert "fix these" in out.lower()
def test_build_chain_uses_optimized_resume_schema(monkeypatch):
    fake_llm = MagicMock()
    fake_structured = MagicMock()
    fake_llm.with_structured_output.return_value = fake_structured
    monkeypatch.setattr(opt_module, "get_llm", lambda: fake_llm)
    opt_module.build_chain()
    fake_llm.with_structured_output.assert_called_once()
    args, _ = fake_llm.with_structured_output.call_args
    assert args[0] is OptimizedResume