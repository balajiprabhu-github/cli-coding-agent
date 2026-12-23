"""Ports: interfaces the inner layers need and outer layers implement."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterator, Sequence, Union

from .context import Context, ContextSpec
from .message import ChatRequest, ToolCall, ToolSpec


class ChatModel(ABC):
    """Anything that can answer a conversation, e.g. a local or hosted LLM."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable label, e.g. 'ollama:qwen3.5:9b'."""

    @abstractmethod
    def stream(self, request: ChatRequest) -> Iterator[Union[str, ToolCall]]:
        """Yield the assistant's reply as text chunks, and each tool call it makes."""


class Tool(ABC):
    """One tool the model may call."""

    @property
    @abstractmethod
    def spec(self) -> ToolSpec:
        """The name, description and argument schema the model is told about."""

    @abstractmethod
    def run(self, **arguments) -> str:
        """Do the work and return the text the model should see.

        Raise an exception to report a failure; its message goes back to the model.
        """


class ContextProvider(ABC):
    """One source of extra messages sent before the conversation."""

    @property
    @abstractmethod
    def spec(self) -> ContextSpec:
        """The unique name and description of this source."""

    @abstractmethod
    def provide(self) -> Context:
        """Return the messages to send now. Called on every request."""


class ToolSet(ABC):
    """The tools the model may call, and the code that runs them."""

    @property
    @abstractmethod
    def specs(self) -> Sequence[ToolSpec]:
        """What the model is told about each tool."""

    @abstractmethod
    def run(self, call: ToolCall) -> str:
        """Run one call and return the text the model should see.

        Must not raise: a failed call returns an 'error: ...' text so the
        model can read it and try again.
        """
