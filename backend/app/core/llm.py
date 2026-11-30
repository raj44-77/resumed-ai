"""
LangChain LLM client factory.
"""
from functools import lru_cache
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_groq import ChatGroq
from app.core.config import settings
class LLMConfigurationError(Exception):
    """Raised when the LLM cannot be constructed from current config."""
@lru_cache(maxsize=1)
def get_llm() -> BaseChatModel:
    """Return a configured ChatGroq client (cached)."""
    if not settings.groq_api_key:
        raise LLMConfigurationError(
            "RESUMED_AI_GROQ_API_KEY is not set. Add it to your .env file."
        )
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=0.2,
        max_retries=2,
        timeout=120.0,
        max_tokens=8192,
    )