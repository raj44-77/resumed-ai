"""
LangChain LLM client factory.
This is the ONLY module that talks to the LLM provider directly.
Every other module goes through get_llm().
Swapping providers (Groq -> OpenAI, etc.) is a one-file change.
"""
from functools import lru_cache
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_groq import ChatGroq
from app.core.config import settings
class LLMConfigurationError(Exception):
    """Raised when the LLM cannot be constructed from current config."""
@lru_cache(maxsize=1)
def get_llm() -> BaseChatModel:
    """
    Return a configured ChatGroq client.
    Cached: the client is constructed once per process and reused.
    Raises LLMConfigurationError if the API key is missing.
    """
    if not settings.groq_api_key:
        raise LLMConfigurationError(
            "RESUMED_AI_GROQ_API_KEY is not set. "
            "Add it to your .env file."
        )
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=0.2,
        max_retries=2,
    )