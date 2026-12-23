"""Use case: hold a conversation with a model.

The model is STATELESS, so "memory" is the history we re-send every turn.
Every request we send is also recorded, so it can be inspected later.

When the model asks for tools, we run them, add the results to the history
and call the model again, until it answers without asking for more.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Optional, Tuple, Union

from ..domain.message import ChatRequest, Message, Role, ToolCall
from ..domain.ports import ChatModel, ToolSet
from .context_registry import ContextRegistry

# A safety valve: stop a model that keeps calling tools forever.
MAX_TOOL_ROUNDS = 8


@dataclass(frozen=True)
class Turn:
    """One call to the model: what was sent, and what came back."""

    request: ChatRequest
    reply: Optional[str] = None
    error: Optional[str] = None
    tool_calls: Tuple[ToolCall, ...] = ()


@dataclass(frozen=True)
class ToolRun:
    """Yielded by ask() after a tool ran, so the interface can show it."""

    call: ToolCall
    result: str


class ChatSession:
    def __init__(
        self,
        model: ChatModel,
        system_prompt: str,
        tools: Optional[ToolSet] = None,
        context: Optional[ContextRegistry] = None,
    ):
        self._model = model
        self._system_prompt = system_prompt
        self._tools = tools  # the tools the model may call; also runs them
        self._context = context  # extra messages sent before the conversation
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

    def ask(self, text: str) -> Iterator[Union[str, ToolRun]]:
        """Send a user message and yield the reply chunks as they arrive.

        Each tool that runs is yielded as a ToolRun. If the model fails or is
        interrupted, everything this turn added to the history is removed, so
        the history never ends with an unanswered message.
        """
        start = len(self._history)
        self._history.append(Message(Role.USER, text))
        try:
            for _ in range(MAX_TOOL_ROUNDS):
                request = self._build_request()
                reply, calls = yield from self._round(request)
                self._history.append(Message(Role.ASSISTANT, reply, tool_calls=tuple(calls)))
                if not calls:
                    return
                for call in calls:
                    result = self._run_tool(call)
                    self._history.append(Message(Role.TOOL, result, tool_name=call.name))
                    yield ToolRun(call, result)
            raise RuntimeError(f"the model asked for tools in more than {MAX_TOOL_ROUNDS} rounds")
        except BaseException:
            del self._history[start:]
            raise

    def _build_request(self) -> ChatRequest:
        extra = self._context.messages() if self._context else ()
        tools = tuple(self._tools.specs) if self._tools else ()
        return ChatRequest(self._system_prompt, (*extra, *self.history), tools)

    def _round(self, request: ChatRequest) -> Iterator[str]:
        """One model call. Yields the text chunks; returns (reply text, tool calls)."""
        text: list = []
        calls: list = []
        try:
            for piece in self._model.stream(request):
                if isinstance(piece, ToolCall):
                    calls.append(piece)
                else:
                    text.append(piece)
                    yield piece
        except BaseException as e:
            self._turns.append(
                Turn(request, "".join(text) or None, f"{type(e).__name__}: {e}", tuple(calls))
            )
            raise
        reply = "".join(text)
        self._turns.append(Turn(request, reply, tool_calls=tuple(calls)))
        return reply, calls

    def _run_tool(self, call: ToolCall) -> str:
        if self._tools is None:
            return "error: no tools are enabled"
        return self._tools.run(call)
