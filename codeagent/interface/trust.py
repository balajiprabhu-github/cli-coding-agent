"""The trust prompt: the user must agree before codeagent works in a folder."""

from __future__ import annotations

import sys
from typing import Callable

from ..infrastructure.trust_store import is_trusted, trust

NOTICE = """\
codeagent can read, create, update and delete files in this folder, and it
sends their contents to the model it talks to.

Trust this folder?"""


def ensure_trusted(folder: str, ask: Callable[[str], str] = input) -> bool:
    """Return True if the folder is trusted, asking the user first if it is not.

    Without a terminal to ask on, an untrusted folder is refused.
    """
    if is_trusted(folder):
        return True
    if not sys.stdin.isatty():
        print(f"error: {folder} is not trusted; run codeagent in a terminal to trust it.", file=sys.stderr)
        return False
    print(f"\n{NOTICE}\n  folder: {folder}")
    try:
        answer = ask("Type 'yes' to trust, anything else to quit: ")
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    if answer.strip().lower() not in ("yes", "y"):
        return False
    trust(folder)
    return True
