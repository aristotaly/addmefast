from __future__ import annotations

from shopassist.core.settings import settings
from shopassist.integrations.llm.ollama_client import OllamaClient
from shopassist.integrations.llm.openai_compat_client import OpenAICompatClient


def get_llm_client():
    if settings.llm_provider == "openai_compat":
        return OpenAICompatClient()
    return OllamaClient()

