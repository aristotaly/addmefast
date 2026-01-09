"""Ollama LLM provider adapter."""

import httpx

from shopassist.core.config import settings
from shopassist.core.exceptions import LLMError
from shopassist.integrations.llm.base import LLMProvider, LLMResponse


class OllamaProvider(LLMProvider):
    """Ollama LLM provider."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
    ):
        """
        Initialize Ollama provider.

        Args:
            base_url: Ollama API base URL
            model: Model name
        """
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model

    @property
    def model_name(self) -> str:
        """Return the model name."""
        return f"ollama/{self.model}"

    async def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        stop: list[str] | None = None,
    ) -> LLMResponse:
        """Generate a completion using Ollama."""
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": full_prompt,
                        "stream": False,
                        "options": {
                            "temperature": temperature,
                            "num_predict": max_tokens,
                            "stop": stop or [],
                        },
                    },
                    timeout=120.0,
                )

                if response.status_code != 200:
                    raise LLMError(
                        f"Ollama API error: {response.status_code} - {response.text}"
                    )

                data = response.json()

                return LLMResponse(
                    content=data.get("response", ""),
                    model=self.model_name,
                    usage={
                        "prompt_tokens": data.get("prompt_eval_count", 0),
                        "completion_tokens": data.get("eval_count", 0),
                    },
                    finish_reason=data.get("done_reason"),
                    raw_response=data,
                )

        except httpx.RequestError as e:
            raise LLMError(f"Failed to connect to Ollama: {e}")

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        stop: list[str] | None = None,
    ) -> LLMResponse:
        """Generate a chat completion using Ollama."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model,
                        "messages": messages,
                        "stream": False,
                        "options": {
                            "temperature": temperature,
                            "num_predict": max_tokens,
                            "stop": stop or [],
                        },
                    },
                    timeout=120.0,
                )

                if response.status_code != 200:
                    raise LLMError(
                        f"Ollama API error: {response.status_code} - {response.text}"
                    )

                data = response.json()
                message = data.get("message", {})

                return LLMResponse(
                    content=message.get("content", ""),
                    model=self.model_name,
                    usage={
                        "prompt_tokens": data.get("prompt_eval_count", 0),
                        "completion_tokens": data.get("eval_count", 0),
                    },
                    finish_reason=data.get("done_reason"),
                    raw_response=data,
                )

        except httpx.RequestError as e:
            raise LLMError(f"Failed to connect to Ollama: {e}")
