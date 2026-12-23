"""Extra messages sent with a request, placed before the conversation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

from .message import Message


@dataclass(frozen=True)
class ContextSpec:
    """Describes one context source: its unique name and what it adds."""

    name: str
    description: str


@dataclass(frozen=True)
class Context:
    messages: Tuple[Message, ...] = ()
