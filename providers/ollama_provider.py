"""Local models via Ollama (no API key needed)."""

from __future__ import annotations

import os

from .base import Provider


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
