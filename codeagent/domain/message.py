"""Core entities. Pure Python: knows nothing about models, terminals or I/O."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple


class Role(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass(frozen=True)
class ToolCall:
    """A request from the model to run one tool with these arguments."""

    name: str
    arguments: dict

    def to_dict(self) -> dict:
        return {"function": {"name": self.name, "arguments": self.arguments}}


@dataclass(frozen=True)
class Message:
    role: Role
    content: str
    tool_calls: Tuple[ToolCall, ...] = ()  # set on assistant messages that call tools
    tool_name: Optional[str] = None  # set on tool messages: which tool produced the result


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


def _message_dict(message: Message) -> dict:
    data = {"role": message.role.value, "content": message.content}
    if message.tool_calls:
        data["tool_calls"] = [call.to_dict() for call in message.tool_calls]
    if message.tool_name:
        data["tool_name"] = message.tool_name
    return data


@dataclass(frozen=True)
class ChatRequest:
    """Everything the model sees on one call: system prompt, history, tools."""

    system: str
    messages: Tuple[Message, ...]
    tools: Tuple[ToolSpec, ...] = ()

    def to_dict(self) -> dict:
        """The JSON payload sent to the model (system prompt goes first)."""
        messages = [{"role": "system", "content": self.system}]
        messages += [_message_dict(m) for m in self.messages]
        return {"messages": messages, "tools": [t.to_dict() for t in self.tools]}
