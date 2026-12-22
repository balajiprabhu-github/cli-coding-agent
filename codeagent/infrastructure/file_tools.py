"""File tools: list, read, create, update and delete text files in the working folder.

Every path goes through safety.Guard first. Failures come back as 'error: ...'
text, so the model can read the reason and try something else.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Dict, Sequence

from ..domain.message import ToolCall, ToolSpec
from ..domain.ports import ToolSet
from .safety import MAX_READ_BYTES, MAX_WRITE_BYTES, PROTECTED_NAMES, Guard, SafetyError, check_size

MAX_LIST_ENTRIES = 200


def _spec(name: str, description: str, properties: dict, required: list) -> ToolSpec:
    return ToolSpec(
        name=name,
        description=description,
        parameters={"type": "object", "properties": properties, "required": required},
    )


PATH = {"type": "string", "description": "Path relative to the working folder, e.g. 'src/app.py'."}
CONTENT = {"type": "string", "description": "The full text of the file."}

SPECS = [
    _spec("list_files", "List the files and folders in a folder of the working folder.",
          {"path": {"type": "string", "description": "Folder to list. Use '.' for the working folder."}},
          []),
    _spec("read_file", "Read a text file.", {"path": PATH}, ["path"]),
    _spec("create_file", "Create a new text file. Fails if the file already exists.",
          {"path": PATH, "content": CONTENT}, ["path", "content"]),
    _spec("update_file", "Replace the whole content of an existing text file.",
          {"path": PATH, "content": CONTENT}, ["path", "content"]),
    _spec("delete_file", "Delete an existing file. Folders cannot be deleted.", {"path": PATH}, ["path"]),
]


def _check_content(content) -> None:
    if not isinstance(content, str):
        raise SafetyError("content must be a string")
    check_size(content, MAX_WRITE_BYTES, "content")


class FileTools(ToolSet):
    def __init__(self, root: "str | Path"):
        self._guard = Guard(root)
        self._handlers: Dict[str, Callable[..., str]] = {
            "list_files": self._list_files,
            "read_file": self._read_file,
            "create_file": self._create_file,
            "update_file": self._update_file,
            "delete_file": self._delete_file,
        }

    @property
    def specs(self) -> Sequence[ToolSpec]:
        return SPECS

    def run(self, call: ToolCall) -> str:
        handler = self._handlers.get(call.name)
        if handler is None:
            return f"error: unknown tool {call.name!r}"
        try:
            return handler(**call.arguments)
        except SafetyError as e:
            return f"error: {e}"
        except Exception as e:  # bad arguments, disk errors, ...: the model must get a text reply
            return f"error: {e}"

    # --- read ---------------------------------------------------------------

    def _list_files(self, path: str = ".") -> str:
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

    def _read_file(self, path: str) -> str:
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

    # --- create / update / delete ---------------------------------------------

    def _create_file(self, path: str, content: str) -> str:
        real = self._guard.resolve(path)
        _check_content(content)
        if os.path.lexists(real):
            raise SafetyError(f"{path!r} already exists; use update_file to change it")
        os.makedirs(os.path.dirname(real), exist_ok=True)
        with open(real, "x", encoding="utf-8") as f:  # "x": fail rather than overwrite
            f.write(content)
        return f"created {path}"

    def _update_file(self, path: str, content: str) -> str:
        real = self._guard.resolve(path)
        _check_content(content)
        if not os.path.isfile(real):
            raise SafetyError(f"{path!r} does not exist; use create_file to make it")
        with open(real, "w", encoding="utf-8") as f:
            f.write(content)
        return f"updated {path}"

    def _delete_file(self, path: str) -> str:
        real = self._guard.resolve(path)
        if not os.path.isfile(real):
            raise SafetyError(f"{path!r} is not a file (folders cannot be deleted)")
        os.remove(real)
        return f"deleted {path}"
