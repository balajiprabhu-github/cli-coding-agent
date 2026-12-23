"""Composition root: the only place that knows every layer and wires them together."""

from __future__ import annotations

import os
import sys

from .application.chat_session import ChatSession
from .application.context_registry import ContextRegistry
from .application.tool_registry import ToolRegistry
from .infrastructure.agent_md import AgentMd
from .infrastructure.factory import create_model
from .infrastructure.file_tools import builtin_tools
from .interface.cli import Repl
from .interface.trust import ensure_trusted

SYSTEM_PROMPT = (
    "You are a helpful coding assistant. Be concise. "
    "You can list, read, create, update and delete text files with the file tools. "
    "Paths are relative to the folder the user started codeagent in."
)


def main() -> None:
    folder = os.getcwd()
    # Nothing below runs, and the model is never contacted, until the folder is trusted.
    if not ensure_trusted(folder):
        sys.exit(1)
    tools = ToolRegistry()
    for tool in builtin_tools(folder):
        tools.register(tool)
    context = ContextRegistry()
    context.register(AgentMd(folder))
    session = ChatSession(create_model(), SYSTEM_PROMPT, tools=tools, context=context)
    Repl(session).run()

if __name__ == "__main__":
    main()
