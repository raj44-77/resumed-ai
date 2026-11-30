"""
Tests for the LLM factory.
These tests use monkeypatching - no real API calls.
"""
import pytest
from app.core import llm as llm_module
from app.core.llm import LLMConfigurationError, get_llm
pytestmark = pytest.mark.unit
def test_get_llm_raises_when_no_key(monkeypatch):
    """Missing API key raises a clear, specific error."""
    class _Settings:
        groq_api_key = ""
        groq_model = "openai/gpt-oss-120b"
    monkeypatch.setattr(llm_module, "settings", _Settings())
    get_llm.cache_clear()
    with pytest.raises(LLMConfigurationError):
        get_llm()
def test_get_llm_returns_cached_instance(monkeypatch):
    """get_llm() is a singleton per process."""
    class _Settings:
        groq_api_key = "gsk_fake"
        groq_model = "openai/gpt-oss-120b"
    monkeypatch.setattr(llm_module, "settings", _Settings())
    get_llm.cache_clear()
    a = get_llm()
    b = get_llm()
    assert a is b