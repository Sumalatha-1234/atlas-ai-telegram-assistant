"""
OpenAI-compatible LLM abstraction layer.

`LLMClient` is an abstract base class so the rest of the app never depends
on a concrete vendor. `OpenAICompatibleClient` talks to any endpoint that
implements the `POST /chat/completions` contract — OpenAI itself, Azure
OpenAI (with a small base_url change), Together AI, Groq, Ollama's OpenAI
shim, vLLM, etc. Swapping providers is a one-line env var change
(LLM_BASE_URL / LLM_MODEL / LLM_API_KEY), no code changes required.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import get_settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ChatMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


class LLMClient(ABC):
    @abstractmethod
    async def complete(self, messages: list[ChatMessage], temperature: float | None = None,
                        max_tokens: int | None = None) -> str:
        """Return the assistant's text completion for a list of chat messages."""
        raise NotImplementedError


class OpenAICompatibleClient(LLMClient):
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.llm_api_key
        self.base_url = settings.llm_base_url.rstrip("/")
        self.model = settings.llm_model
        self.default_temperature = settings.llm_temperature
        self.default_max_tokens = settings.llm_max_tokens

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    async def complete(self, messages: list[ChatMessage], temperature: float | None = None,
                        max_tokens: int | None = None) -> str:
        if not self.api_key:
            logger.warning("LLM_API_KEY is not set — returning a stub response.")
            return ("I can't reach the language model right now because no LLM_API_KEY is "
                    "configured. Please set one in your .env file.")

        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature if temperature is not None else self.default_temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.default_max_tokens,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError):
            logger.error("Unexpected LLM response shape: %s", data)
            return "I had trouble generating a response just now — please try again."


_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """Factory / singleton accessor. Swap the concrete class here to
    change providers globally without touching call sites."""
    global _client
    if _client is None:
        _client = OpenAICompatibleClient()
    return _client
