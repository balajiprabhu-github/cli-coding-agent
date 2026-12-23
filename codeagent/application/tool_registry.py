"""Registry of tools: sends their schemas to the model and runs each call.

Register tools one by one. The registry is itself a ToolSet, so the session
only talks to one object. A tool that fails is reported to the model as
'error: ...' text, so the model can read the reason and try again.
"""

from __future__ import annotations

from typing import Dict, Sequence

from ..domain.message import ToolCall, ToolSpec
from ..domain.ports import Tool, ToolSet


class ToolRegistry(ToolSet):
    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        name = tool.spec.name
        if name in self._tools:
            raise ValueError(f"tool {name!r} is already registered")
        self._tools[name] = tool

    @property
    def specs(self) -> Sequence[ToolSpec]:
        return tuple(tool.spec for tool in self._tools.values())

    def run(self, call: ToolCall) -> str:
        tool = self._tools.get(call.name)
        if tool is None:
            return f"error: unknown tool {call.name!r}"
        try:
            return tool.run(**call.arguments)
        except Exception as e:  # bad arguments, refused paths, disk errors, ...
            return f"error: {e}"
