"""Model providers — one tiny interface, many backends.

The agent only needs one thing from a model: given the conversation so far,
yield text chunks as they arrive. Every provider implements exactly that:

    provider.stream(messages, system) -> Iterator[str]

`messages` is the neutral format [{"role": "user"|"assistant", "content": str}].
Each provider translates it to its own SDK's format. SDKs are imported lazily,
so you only need to install the one you actually use.

Pick one at runtime with env vars (see `get_provider`):

    PROVIDER=ollama     (default)  MODEL=qwen3.5:9b   OLLAMA_HOST=http://localhost:11434
    PROVIDER=anthropic             MODEL=claude-sonnet-5-5   ANTHROPIC_API_KEY=...
    PROVIDER=gemini                MODEL=gemini-2.5-flash    GEMINI_API_KEY=...
    PROVIDER=openai                MODEL=gpt-5               OPENAI_API_KEY=...

To add another backend: subclass `Provider`, implement `stream`, and add it
to `PROVIDERS` at the bottom.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Iterator


class Provider(ABC):
    def __init__(self, model: str):
        self.model = model

    @abstractmethod
    def stream(self, messages: list, system: str) -> Iterator[str]:
        """Yield the assistant's reply as text chunks."""

    @property
    def name(self) -> str:
        return f"{type(self).__name__.replace('Provider', '').lower()}:{self.model}"


class OllamaProvider(Provider):
    def __init__(self, model: str, host: str | None = None):
        super().__init__(model)
        from ollama import Client

        self.client = Client(host=host or os.environ.get("OLLAMA_HOST", "http://localhost:11434"))

    def stream(self, messages, system):
        payload = [{"role": "system", "content": system}] + messages
        # think=False: skip the "thinking" phase of models like qwen3.5.
        for chunk in self.client.chat(model=self.model, messages=payload, stream=True, think=False):
            yield chunk.message.content or ""


class AnthropicProvider(Provider):
    def __init__(self, model: str, api_key: str | None = None):
        super().__init__(model)
        import anthropic

        self.client = anthropic.Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))

    def stream(self, messages, system):
        # Anthropic takes the system prompt as a separate argument.
        with self.client.messages.stream(
            model=self.model, system=system, messages=messages, max_tokens=4096
        ) as s:
            yield from s.text_stream


class GeminiProvider(Provider):
    def __init__(self, model: str, api_key: str | None = None):
        super().__init__(model)
        from google import genai

        self.client = genai.Client(
            api_key=api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        )

    def stream(self, messages, system):
        from google.genai import types

        # Gemini calls the assistant role "model" and wraps text in "parts".
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ]
        config = types.GenerateContentConfig(system_instruction=system)
        for chunk in self.client.models.generate_content_stream(
            model=self.model, contents=contents, config=config
        ):
            yield chunk.text or ""


class OpenAIProvider(Provider):
    """OpenAI, or any OpenAI-compatible server (set OPENAI_BASE_URL)."""

    def __init__(self, model: str, api_key: str | None = None, base_url: str | None = None):
        super().__init__(model)
        from openai import OpenAI

        self.client = OpenAI(
            api_key=api_key or os.environ.get("OPENAI_API_KEY"),
            base_url=base_url or os.environ.get("OPENAI_BASE_URL"),
        )

    def stream(self, messages, system):
        payload = [{"role": "system", "content": system}] + messages
        for chunk in self.client.chat.completions.create(
            model=self.model, messages=payload, stream=True
        ):
            if chunk.choices:
                yield chunk.choices[0].delta.content or ""


PROVIDERS = {
    "ollama": (OllamaProvider, "qwen3.5:9b"),
    "anthropic": (AnthropicProvider, "claude-sonnet-5-5"),
    "gemini": (GeminiProvider, "gemini-2.5-flash"),
    "openai": (OpenAIProvider, "gpt-5"),
}


def get_provider(name: str | None = None, model: str | None = None) -> Provider:
    """Build a provider from arguments, falling back to PROVIDER / MODEL env vars."""
    name = (name or os.environ.get("PROVIDER", "ollama")).lower()
    if name not in PROVIDERS:
        raise ValueError(f"unknown provider {name!r}; choose from: {', '.join(PROVIDERS)}")
    cls, default_model = PROVIDERS[name]
    return cls(model or os.environ.get("MODEL", default_model))
