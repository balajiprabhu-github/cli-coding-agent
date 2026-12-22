"""Composition root: the only place that knows every layer and wires them together."""

from __future__ import annotations

from .application.chat_session import ChatSession
from .infrastructure.factory import create_model
from .interface.cli import Repl

SYSTEM_PROMPT = "You are a helpful coding assistant. Be concise."


def main() -> None:
    session = ChatSession(create_model(), SYSTEM_PROMPT)
    Repl(session).run()

if __name__ == "__main__":
    main()
