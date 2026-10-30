"""LLM seam: ask for a JSON answer. Adapters: Groq (here) and a fake for tests.

Groq is called over plain HTTP on its OpenAI-compatible endpoint, in JSON mode.
"""

from dataclasses import dataclass
from typing import Protocol

import httpx

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


@dataclass(frozen=True)
class LLMReply:
    text: str
    prompt_tokens: int
    completion_tokens: int


class LLMError(Exception):
    """Base class for every error an adapter raises."""


class RateLimited(LLMError):
    def __init__(self, retry_after: float) -> None:
        super().__init__(f"rate limited, retry after {retry_after} s")
        self.retry_after = retry_after


class BadOutput(LLMError):
    """The model's reply was not valid JSON; asking again may work."""


class LLMUnavailable(LLMError):
    pass


class LLMClient(Protocol):
    model: str

    def complete_json(self, system: str, user: str) -> LLMReply: ...


class GroqClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        max_completion_tokens: int = 1500,
        reasoning_effort: str | None = None,
    ) -> None:
        self.model = model
        self._api_key = api_key
        self._max_completion_tokens = max_completion_tokens
        # Reasoning models (gpt-oss) think before answering; that thinking counts as output tokens.
        self._reasoning_effort = reasoning_effort

    def complete_json(self, system: str, user: str) -> LLMReply:
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {"type": "json_object"},
            "temperature": 0.4,
            "max_completion_tokens": self._max_completion_tokens,
        }
        if self._reasoning_effort:
            body["reasoning_effort"] = self._reasoning_effort
        try:
            response = httpx.post(
                GROQ_URL,
                json=body,
                headers={"Authorization": f"Bearer {self._api_key}"},
                timeout=60,
            )
        except httpx.HTTPError as exc:
            raise LLMUnavailable(f"could not reach Groq: {exc}") from exc

        if response.status_code == 429:
            raise RateLimited(float(response.headers.get("retry-after", 10)))
        if response.status_code == 400 and "json_validate_failed" in response.text:
            raise BadOutput("Groq rejected the model's reply as invalid JSON")
        if response.status_code >= 400:
            raise LLMUnavailable(f"Groq returned {response.status_code}: {response.text[:300]}")

        data = response.json()
        return LLMReply(
            text=data["choices"][0]["message"]["content"],
            prompt_tokens=data["usage"]["prompt_tokens"],
            completion_tokens=data["usage"]["completion_tokens"],
        )
