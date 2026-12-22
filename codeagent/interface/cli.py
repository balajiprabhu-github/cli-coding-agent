"""Terminal REPL: reads input, calls the use case, prints the result."""

from __future__ import annotations

import json
import sys

from ..application.chat_session import ChatSession, ToolRun
from .progress import Spinner
from .welcome import show_welcome


def _describe(run: ToolRun) -> str:
    """One line for the terminal: the call, then the first line of its result."""
    args = ", ".join(f"{k}={v!r}" for k, v in run.call.arguments.items())
    first = run.result.splitlines()[0] if run.result else ""
    if len(first) > 80:
        first = first[:77] + "..."
    return f"{run.call.name}({args}) -> {first}"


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

            if user_input.split()[0] == "/inspect":
                self._inspect(user_input.split()[1:])
                continue

            self._ask(user_input)

    def _inspect(self, args: list) -> None:
        """Print the JSON requests sent to the model: the latest, or all with `all`."""
        if args not in ([], ["all"]):
            print("usage: /inspect [all]")
            return
        turns = self._session.turns
        if not turns:
            print("(nothing has been sent to the model yet)")
            return
        first = 0 if args else len(turns) - 1
        entries = [
            {
                "turn": number,
                "model": self._session.model_name,
                "request": turn.request.to_dict(),
                "reply": turn.reply,
                "tool_calls": [call.to_dict() for call in turn.tool_calls],
                "error": turn.error,
            }
            for number, turn in enumerate(turns[first:], start=first + 1)
        ]
        print(json.dumps(entries if args else entries[0], indent=2, ensure_ascii=False))

    def _ask(self, text: str) -> None:
        spinner = Spinner("thinking")
        spinner.start()
        try:
            for piece in self._session.ask(text):
                spinner.stop()  # clear the spinner before anything is printed
                if isinstance(piece, ToolRun):
                    print(f"\n  [tool] {_describe(piece)}")
                    spinner.start("thinking")  # the model reads the result next
                else:
                    print(piece, end="", flush=True)
            print()
        except Exception as e:  # server down, model missing, ...
            print()
            print(f"error: {e}", file=sys.stderr)
        finally:
            spinner.stop()
