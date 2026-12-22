"""Use case: hold a conversation with a model.

The model is STATELESS, so "memory" is the history we re-send every turn.
Every request we send is also recorded, so it can be inspected later.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Optional, Sequence, Tuple

from ..domain.message import ChatRequest, Message, Role, ToolSpec
from ..domain.ports import ChatModel


@dataclass(frozen=True)
class Turn:
    """One call to the model: what was sent, and what came back."""

    request: ChatRequest
    reply: Optional[str] = None
    error: Optional[str] = None


class ChatSession:
    def __init__(self, model: ChatModel, system_prompt: str, tools: Sequence[ToolSpec] = ()):
        self._model = model
        self._system_prompt = system_prompt
        self._tools = tuple(tools)
        self._history: list = []
        self._turns: list = []

    @property
    def model_name(self) -> str:
        return self._model.name

    @property
    def history(self) -> Tuple[Message, ...]:
        return tuple(self._history)

    @property
    def turns(self) -> Tuple[Turn, ...]:
        """Every request sent this session, oldest first. Survives clear()."""
        return tuple(self._turns)

    def clear(self) -> None:
        self._history.clear()

    def ask(self, text: str) -> Iterator[str]:
        """Send a user message and yield the reply chunks as they arrive.

        If the model fails or is interrupted, the user turn is dropped from
        the history so it never has an unanswered message.
        """
        self._history.append(Message(Role.USER, text))
        request = ChatRequest(self._system_prompt, self.history, self._tools)
        reply: list = []
        try:
            for piece in self._model.stream(request):
                reply.append(piece)
                yield piece
        except BaseException as e:
            self._history.pop()
            self._turns.append(Turn(request, "".join(reply) or None, f"{type(e).__name__}: {e}"))
            raise
        text_reply = "".join(reply)
        self._history.append(Message(Role.ASSISTANT, text_reply))
        self._turns.append(Turn(request, text_reply))
