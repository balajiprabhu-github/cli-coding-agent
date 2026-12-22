"""Terminal REPL: reads input, calls the use case, prints the result."""

from __future__ import annotations

import sys

from ..application.chat_session import ChatSession
from .welcome import show_welcome


class Repl:
    def __init__(self, session: ChatSession):
        self._session = session

    def run(self) -> None:
        show_welcome(self._session.model_name)

        while True:
            try:
                user_input = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if not user_input:
                continue
            if user_input == "/exit":
                break
            if user_input == "/clear":
                self._session.clear()
                print("(history cleared)")
                continue
            if user_input == "/history":
                for m in self._session.history:
                    print(f"[{m.role.value}] {m.content[:80]}")
                continue

            self._ask(user_input)

    def _ask(self, text: str) -> None:
        try:
            for piece in self._session.ask(text):
                print(piece, end="", flush=True)
            print()
        except Exception as e:  # server down, model missing, ...
            print()
            print(f"error: {e}", file=sys.stderr)
