"""The welcome panel shown when the REPL starts."""

from __future__ import annotations

import os
import shutil
import sys

CYAN, BOLD, DIM = "36", "1", "2"

COMMANDS = [
    ("/clear", "forget the conversation"),
    ("/history", "show the messages so far"),
    ("/inspect [all]", "show the request sent to the model"),
    ("/exit", "quit (or Ctrl+D)"),
]


def _paint(text: str, code: str) -> str:
    """Color the text, unless output is piped or NO_COLOR is set."""
    if not sys.stdout.isatty() or "NO_COLOR" in os.environ:
        return text
    return f"\033[{code}m{text}\033[0m"


def _fit(text: str, width: int) -> str:
    """Cut text that is too long for the box."""
    return text if len(text) <= width else text[: width - 3] + "..."


def show_welcome(model: str) -> None:
    # Inner width of the box: follow the terminal, within sensible limits.
    width = max(30, min(shutil.get_terminal_size().columns - 4, 60))

    cwd = os.getcwd()
    home = os.path.expanduser("~")
    if cwd == home or cwd.startswith(home + os.sep):
        cwd = "~" + cwd[len(home):]

    # Shorten a long path from the left, so the folder name stays visible.
    room = width - len("folder  ")
    if len(cwd) > room:
        cwd = "..." + cwd[-(room - 3):]

    def row(text: str = "", code: str = "") -> None:
        text = _fit(text, width)
        body = _paint(text, code) if code else text
        side = _paint("│", CYAN)
        print(f"{side} {body}{' ' * (width - len(text))} {side}")

    print(_paint("╭" + "─" * (width + 2) + "╮", CYAN))
    row(">_ codeagent", BOLD)
    row("your local coding assistant", DIM)
    row()
    row(f"model   {model}")
    row(f"folder  {cwd}")
    row()
    pad = max(len(command) for command, _ in COMMANDS) + 2
    for command, help_text in COMMANDS:
        row(f"{command:<{pad}}{help_text}", DIM)
    print(_paint("╰" + "─" * (width + 2) + "╯", CYAN))
