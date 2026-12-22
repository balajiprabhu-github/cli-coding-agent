"""Ports: interfaces the inner layers need and outer layers implement."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterator

from .message import ChatRequest


class ChatModel(ABC):
    """Anything that can answer a conversation, e.g. a local or hosted LLM."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable label, e.g. 'ollama:qwen3.5:9b'."""

    @abstractmethod
    def stream(self, request: ChatRequest) -> Iterator[str]:
        """Yield the assistant's reply as text chunks."""
