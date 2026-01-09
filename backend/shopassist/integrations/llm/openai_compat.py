"""OpenAI-compatible LLM provider adapter."""

import httpx

from shopassist.core.config import settings
from shopassist.core.exceptions import LLMError
from shopassist.integrations.llm.base import LLMProvider, LLMResponse


class OpenAICompatProvider(LLMProvider):
    """OpenAI-compatible LLM provider."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ):
        """
        Initialize OpenAI-compatible provider.

        Args:
            api_key: API key
            base_url: API base URL
            model: Model name
        """
        self.api_key = api_key or settings.openai_api_key
        self.base_url = (base_url or settings.openai_base_url).rstrip("/")
        self.model = model or settings.openai_model

    @property
    def model_name(self) -> str:
        """Return the model name."""
        return f"openai/{self.model}"

    async def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        stop: list[str] | None = None,
    ) -> LLMResponse:
        """Generate a completion using chat API (completions endpoint deprecated)."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        return await self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stop=stop,
        )

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        stop: list[str] | None = None,
    ) -> LLMResponse:
        """Generate a chat completion."""
        if not self.api_key:
            raise LLMError("OpenAI API key not configured")

        try:
            async with httpx.AsyncClient() as client:
                request_body = {
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                }
                if stop:
                    request_body["stop"] = stop

                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=request_body,
                    timeout=120.0,
                )

                if response.status_code != 200:
                    raise LLMError(
                        f"OpenAI API error: {response.status_code} - {response.text}"
                    )

                data = response.json()
                choice = data.get("choices", [{}])[0]
                message = choice.get("message", {})
                usage = data.get("usage", {})

                return LLMResponse(
                    content=message.get("content", ""),
                    model=self.model_name,
                    usage={
                        "prompt_tokens": usage.get("prompt_tokens", 0),
                        "completion_tokens": usage.get("completion_tokens", 0),
                    },
                    finish_reason=choice.get("finish_reason"),
                    raw_response=data,
                )

        except httpx.RequestError as e:
            raise LLMError(f"Failed to connect to OpenAI API: {e}")
