"""The Provider interface: the one thing every model backend must do."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterator


class Provider(ABC):
    def __init__(self, model: str):
        self.model = model

    @abstractmethod
    def stream(self, messages: list, system: str) -> Iterator[str]:
        """Yield the assistant's reply as text chunks.

        `messages` is a list like [{"role": "user" | "assistant", "content": "..."}].
        """

    @property
    def name(self) -> str:
        return f"{type(self).__name__.replace('Provider', '').lower()}:{self.model}"
