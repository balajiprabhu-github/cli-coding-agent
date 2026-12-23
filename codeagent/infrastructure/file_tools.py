"""Built-in tools: list, read, create, update and delete text files in the working folder.

Each tool is its own class, registered by name in the ToolRegistry. Every path
goes through safety.Guard first; a refusal raises, and the registry reports the
reason to the model.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List

from ..domain.message import ToolSpec
from ..domain.ports import Tool
from .safety import MAX_READ_BYTES, MAX_WRITE_BYTES, PROTECTED_NAMES, Guard, SafetyError, check_size

MAX_LIST_ENTRIES = 200

PATH = {"type": "string", "description": "Path relative to the working folder, e.g. 'src/app.py'."}
CONTENT = {"type": "string", "description": "The full text of the file."}


def _spec(name: str, description: str, properties: dict, required: list) -> ToolSpec:
    return ToolSpec(
        name=name,
        description=description,
        parameters={"type": "object", "properties": properties, "required": required},
    )


def _check_content(content) -> None:
    if not isinstance(content, str):
        raise SafetyError("content must be a string")
    check_size(content, MAX_WRITE_BYTES, "content")


class _FileTool(Tool):
    SPEC: ToolSpec

    def __init__(self, guard: Guard):
        self._guard = guard

    @property
    def spec(self) -> ToolSpec:
        return self.SPEC


class ListFiles(_FileTool):
    SPEC = _spec(
        "list_files", "List the files and folders in a folder of the working folder.",
        {"path": {"type": "string", "description": "Folder to list. Use '.' for the working folder."}},
        [],
    )

    def run(self, path: str = ".") -> str:
        real = self._guard.resolve(path, allow_root=True)
        if not os.path.isdir(real):
            raise SafetyError(f"{path!r} is not a folder")
        entries = sorted(
            (name + "/" if os.path.isdir(os.path.join(real, name)) else name)
            for name in os.listdir(real)
            if name.lower() not in PROTECTED_NAMES
        )
        if not entries:
            return "(empty folder)"
        shown = entries[:MAX_LIST_ENTRIES]
        more = len(entries) - len(shown)
        return "\n".join(shown) + (f"\n... and {more} more" if more else "")


class ReadFile(_FileTool):
    SPEC = _spec("read_file", "Read a text file.", {"path": PATH}, ["path"])

    def run(self, path: str) -> str:
        real = self._guard.resolve(path)
        if not os.path.isfile(real):
            raise SafetyError(f"{path!r} is not a file")
        size = os.path.getsize(real)
        if size > MAX_READ_BYTES:
            raise SafetyError(f"{path!r} is {size} bytes; the read limit is {MAX_READ_BYTES}")
        with open(real, "rb") as f:
            data = f.read()
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            raise SafetyError(f"{path!r} is not a UTF-8 text file")


class CreateFile(_FileTool):
    SPEC = _spec(
        "create_file", "Create a new text file. Fails if the file already exists.",
        {"path": PATH, "content": CONTENT}, ["path", "content"],
    )

    def run(self, path: str, content: str) -> str:
        real = self._guard.resolve(path)
        _check_content(content)
        if os.path.lexists(real):
            raise SafetyError(f"{path!r} already exists; use update_file to change it")
        os.makedirs(os.path.dirname(real), exist_ok=True)
        with open(real, "x", encoding="utf-8") as f:  # "x": fail rather than overwrite
            f.write(content)
        return f"created {path}"


class UpdateFile(_FileTool):
    SPEC = _spec(
        "update_file", "Replace the whole content of an existing text file.",
        {"path": PATH, "content": CONTENT}, ["path", "content"],
    )

    def run(self, path: str, content: str) -> str:
        real = self._guard.resolve(path)
        _check_content(content)
        if not os.path.isfile(real):
            raise SafetyError(f"{path!r} does not exist; use create_file to make it")
        with open(real, "w", encoding="utf-8") as f:
            f.write(content)
        return f"updated {path}"


class DeleteFile(_FileTool):
    SPEC = _spec("delete_file", "Delete an existing file. Folders cannot be deleted.", {"path": PATH}, ["path"])

    def run(self, path: str) -> str:
        real = self._guard.resolve(path)
        if not os.path.isfile(real):
            raise SafetyError(f"{path!r} is not a file (folders cannot be deleted)")
        os.remove(real)
        return f"deleted {path}"


def builtin_tools(root: "str | Path") -> List[Tool]:
    """The built-in tools, all confined to `root` by one shared guard."""
    guard = Guard(root)
    return [ListFiles(guard), ReadFile(guard), CreateFile(guard), UpdateFile(guard), DeleteFile(guard)]
