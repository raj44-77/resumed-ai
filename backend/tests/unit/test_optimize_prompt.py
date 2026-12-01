"""
Tests for the optimize_resume prompt structure.
"""
from unittest.mock import MagicMock
import pytest
from app.prompts import optimize_resume as opt_module
from app.schemas.optimize import OptimizedResume
pytestmark = pytest.mark.unit
def _combined() -> str:
    """Normalize SYSTEM + HUMAN prompt together - the LLM sees both."""
    text = opt_module.SYSTEM_PROMPT + " " + opt_module.HUMAN_PROMPT
    return " ".join(text.lower().split())
def test_prompt_forbids_invented_skills():
    assert "never add a skill" in _combined()
def test_prompt_forbids_changed_dates():
    assert "never change dates" in _combined()
def test_prompt_forbids_invented_metrics():
    assert "never invent numeric achievements" in _combined()
def test_prompt_preserves_project_descriptions():
    assert "never remove a project's description" in _combined()
def test_prompt_preserves_quantified_achievements():
    assert "never remove a quantified achievement" in _combined()
def test_prompt_has_pre_return_checklist():
    assert "pre-return checklist" in _combined()
def test_prompt_requires_skills_dict():
    assert "dict format" in _combined()
    assert "group skills by the original categories" in _combined()
def test_human_prompt_requires_preservation():
    assert "preserve all project descriptions" in _combined()
    assert "no invented facts" in _combined()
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
def test_feedback_with_violations():
    out = opt_module._feedback_section(
        ["Kubernetes (at skills)", "AWS (at skills)"]
    )
    assert "rejected" in out.lower()
    assert "kubernetes" in out.lower()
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