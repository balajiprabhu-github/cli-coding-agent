"""Local models via Ollama (no API key needed)."""

from __future__ import annotations

import os
from typing import Iterator, Sequence

from ..domain.message import Message
from ..domain.ports import ChatModel


class OllamaModel(ChatModel):
    def __init__(self, model: str, host: str | None = None):
        from ollama import Client

        self._model = model
        self._client = Client(host=host or os.environ.get("OLLAMA_HOST", "http://localhost:11434"))

    @property
    def name(self) -> str:
        return f"ollama:{self._model}"

    def stream(self, messages: Sequence[Message], system: str) -> Iterator[str]:
        payload = [{"role": "system", "content": system}]
        payload += [{"role": m.role.value, "content": m.content} for m in messages]
        # think=False: skip the "thinking" phase of models like qwen3.5.
        for chunk in self._client.chat(model=self._model, messages=payload, stream=True, think=False):
            yield chunk.message.content or ""
