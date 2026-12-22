"""Core entities. Pure Python: knows nothing about models, terminals or I/O."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Tuple


class Role(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"


@dataclass(frozen=True)
class Message:
    role: Role
    content: str


@dataclass(frozen=True)
class ToolSpec:
    """A tool the model may call. `parameters` is a JSON Schema for its arguments."""

    name: str
    description: str
    parameters: dict

    def to_dict(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


@dataclass(frozen=True)
class ChatRequest:
    """Everything the model sees on one call: system prompt, history, tools."""

    system: str
    messages: Tuple[Message, ...]
    tools: Tuple[ToolSpec, ...] = ()

    def to_dict(self) -> dict:
        """The JSON payload sent to the model (system prompt goes first)."""
        messages = [{"role": "system", "content": self.system}]
        messages += [{"role": m.role.value, "content": m.content} for m in self.messages]
        return {"messages": messages, "tools": [t.to_dict() for t in self.tools]}
