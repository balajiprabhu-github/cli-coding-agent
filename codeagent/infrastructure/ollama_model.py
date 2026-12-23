"""Local models via Ollama (no API key needed)."""

from __future__ import annotations

import os
from typing import Iterator

from typing import Union

from ..domain.message import ChatRequest, ToolCall
from ..domain.ports import ChatModel


class OllamaModel(ChatModel):
    def __init__(self, model: str, host: str | None = None):
        from ollama import Client

        self._model = model
        self._client = Client(host=host or os.environ.get("OLLAMA_HOST", "http://localhost:11434"))

    @property
    def name(self) -> str:
        return f"ollama:{self._model}"

    def stream(self, request: ChatRequest) -> Iterator[Union[str, ToolCall]]:
        payload = request.to_dict()
        # think=False: skip the "thinking" phase of models like qwen3.5.
        for chunk in self._client.chat(
            model=self._model,
            messages=payload["messages"],
            tools=payload["tools"] or None,
            stream=True,
            think=False,
        ):
            for call in chunk.message.tool_calls or []:
                yield ToolCall(call.function.name, dict(call.function.arguments))
            if chunk.message.content:
                yield chunk.message.content
