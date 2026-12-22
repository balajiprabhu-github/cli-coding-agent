"""Safety guard for the file tools: decides which paths the agent may touch.

Rules:
- Only paths inside the root folder (the folder codeagent was started in).
- Symlinks and '..' are resolved before the check, so a link or a relative
  path cannot lead outside the root.
- The root folder itself cannot be changed, and '.git' is never touched.
- Reads and writes are capped in size.

Every rule is enforced here, so the tools only call resolve() and check_size().
"""

from __future__ import annotations

import os
from pathlib import Path

MAX_READ_BYTES = 200_000
MAX_WRITE_BYTES = 200_000
PROTECTED_NAMES = frozenset({".git"})


class SafetyError(Exception):
    """A requested action is not allowed. The message is safe to show the model."""


class Guard:
    def __init__(self, root: "str | Path"):
        self.root = os.path.realpath(root)

    def resolve(self, path: str, allow_root: bool = False) -> str:
        """Return the real absolute path for `path`, or raise SafetyError.

        `allow_root=True` lets the root folder itself through (for listing it).
        """
        if not isinstance(path, str) or not path.strip():
            raise SafetyError("path must be a non-empty string")
        if "\x00" in path:
            raise SafetyError("path contains a NUL byte")

        # os.path.join keeps an absolute path as-is; realpath resolves '..' and symlinks.
        real = os.path.realpath(os.path.join(self.root, path))

        try:
            inside = os.path.commonpath([self.root, real]) == self.root
        except ValueError:  # different drive on Windows
            inside = False
        if not inside:
            raise SafetyError(f"{path!r} is outside the working folder")

        if real == self.root:
            if allow_root:
                return real
            raise SafetyError("the working folder itself cannot be changed")

        parts = os.path.relpath(real, self.root).split(os.sep)
        if any(part.lower() in PROTECTED_NAMES for part in parts):
            raise SafetyError(f"{path!r} is protected")
        return real


def check_size(text: str, limit: int, what: str) -> None:
    size = len(text.encode("utf-8"))
    if size > limit:
        raise SafetyError(f"{what} is {size} bytes; the limit is {limit}")
