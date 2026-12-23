"""Registry of context providers: extra messages sent before the conversation.

Each provider has a spec (its name) and a handler, provide(), that returns a
Context. It is called on every request, so it can return different messages
each turn. Tools are not here:
see ToolRegistry.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from ..domain.message import Message
from ..domain.ports import ContextProvider


class ContextRegistry:
    def __init__(self) -> None:
        self._providers: Dict[str, ContextProvider] = {}

    @property
    def names(self) -> Tuple[str, ...]:
        return tuple(self._providers)

    def register(self, provider: ContextProvider) -> None:
        name = provider.spec.name
        if name in self._providers:
            raise ValueError(f"context provider {name!r} is already registered")
        self._providers[name] = provider

    def unregister(self, name: str) -> None:
        del self._providers[name]

    def messages(self) -> Tuple[Message, ...]:
        """Every provider's messages, in registration order."""
        messages: List[Message] = []
        for provider in self._providers.values():
            messages.extend(provider.provide().messages)
        return tuple(messages)
