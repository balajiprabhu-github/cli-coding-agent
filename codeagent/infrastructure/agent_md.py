"""Project instructions: read AGENT.md from the trusted folder, like CLAUDE.md.

The file is a context provider, so it is re-read and sent with EVERY request,
ahead of the conversation. It is never stored in the history, so /clear keeps
it and edits to the file take effect on the next message.
"""

from __future__ import annotations

import os

from ..domain.context import Context, ContextSpec
from ..domain.message import Message, Role
from ..domain.ports import ContextProvider

FILENAME = "AGENT.md"
MAX_BYTES = 20_000  # keep a huge file from filling the model's context window

HEADER = (
    f"Project instructions from {FILENAME} (follow them when relevant):\n\n"
)


class AgentMd(ContextProvider):
    def __init__(self, folder: str, filename: str = FILENAME):
        self._filename = filename
        self._path = os.path.join(folder, filename)

    @property
    def spec(self) -> ContextSpec:
        return ContextSpec("agent.md", f"Project instructions from {self._filename} in the working folder.")

    def provide(self) -> Context:
        try:
            with open(self._path, "rb") as f:
                raw = f.read(MAX_BYTES + 1)
        except OSError:  # missing, unreadable or a directory: no context
            return Context()
        text = raw[:MAX_BYTES].decode("utf-8", errors="replace").strip()
        if not text:
            return Context()
        if len(raw) > MAX_BYTES:
            text += f"\n\n[{self._filename} truncated at {MAX_BYTES} bytes]"
        return Context((Message(Role.USER, HEADER + text),))
