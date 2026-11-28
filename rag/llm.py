from __future__ import annotations
import os
from abc import ABC, abstractmethod
from typing import AsyncGenerator
from anthropic import AsyncAnthropic


class BaseLLM(ABC):
    @abstractmethod
    async def stream(self, messages: list[dict]) -> AsyncGenerator[str, None]: ...


class ClaudeClient(BaseLLM):
    def __init__(self, api_key: str, model: str, max_tokens: int = 4096,
                 effort: str = "low", fallback_model: str = ""):
        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model
        self._max_tokens = max_tokens
        self._effort = effort
        self._fallback_model = fallback_model

    async def stream(self, messages: list[dict]) -> AsyncGenerator[str, None]:
        system = next((m["content"] for m in messages if m["role"] == "system"), None)
        user_messages = [m for m in messages if m["role"] != "system"]
        kwargs: dict = {
            "model": self._model,
            "max_tokens": self._max_tokens,  # thinking counts toward this too
            "messages": user_messages,
        }
        if system:
            kwargs["system"] = system
        if self._effort:
            kwargs["output_config"] = {"effort": self._effort}
        if self._fallback_model:
            # On a safety decline, the API re-runs the request on the fallback model in the same call
            kwargs["betas"] = ["server-side-fallback-2026-07-01"]
            kwargs["fallbacks"] = [{"model": self._fallback_model}]
        async with self._client.beta.messages.stream(**kwargs) as stream:
            async for text in stream.text_stream:
                yield text
            final = await stream.get_final_message()
        if final.stop_reason == "refusal":
            yield "Sorry, I can't help with that one. Try asking about Vinay's experience, skills or projects."


def make_llm() -> ClaudeClient:
    return ClaudeClient(
        api_key=os.environ["CLAUDE_API_KEY"],
        # Model settings: see docs/model-lifecycle.md before changing any of these.
        model=os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5"),
        max_tokens=int(os.environ.get("LLM_MAX_TOKENS", "4096")),
        effort=os.environ.get("CLAUDE_EFFORT", "low"),
        fallback_model=os.environ.get("CLAUDE_FALLBACK_MODEL", "claude-sonnet-5"),
    )
