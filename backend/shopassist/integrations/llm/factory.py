"""LLM provider factory."""

from functools import lru_cache

from shopassist.core.config import settings
from shopassist.integrations.llm.base import LLMProvider
from shopassist.integrations.llm.ollama import OllamaProvider
from shopassist.integrations.llm.openai_compat import OpenAICompatProvider


@lru_cache
def get_llm_provider() -> LLMProvider:
    """
    Get the configured LLM provider instance.

    Returns:
        LLMProvider instance based on configuration
    """
    if settings.llm_provider == "openai_compat":
        return OpenAICompatProvider()
    else:
        return OllamaProvider()
