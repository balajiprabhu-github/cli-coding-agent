"""Use case: hold a conversation with a model.

The model is STATELESS, so "memory" is the history we re-send every turn.
"""

from __future__ import annotations

from typing import Iterator, Tuple

from ..domain.message import Message, Role
from ..domain.ports import ChatModel


class ChatSession:
    def __init__(self, model: ChatModel, system_prompt: str):
        self._model = model
        self._system_prompt = system_prompt
        self._history: list = []

    @property
    def model_name(self) -> str:
        return self._model.name

    @property
    def history(self) -> Tuple[Message, ...]:
        return tuple(self._history)

    def clear(self) -> None:
        self._history.clear()

    def ask(self, text: str) -> Iterator[str]:
        """Send a user message and yield the reply chunks as they arrive.

        If the model fails or is interrupted, the user turn is dropped from
        the history so it never has an unanswered message.
        """
        self._history.append(Message(Role.USER, text))
        reply: list = []
        try:
            for piece in self._model.stream(self.history, self._system_prompt):
                reply.append(piece)
                yield piece
        except BaseException:
            self._history.pop()
            raise
        self._history.append(Message(Role.ASSISTANT, "".join(reply)))
