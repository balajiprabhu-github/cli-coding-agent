"""Remembers which folders the user has trusted.

Stored as a JSON list of real folder paths in ~/.codeagent/trusted_folders.json
(override the directory with CODEAGENT_HOME). A missing or unreadable file
means no folder is trusted.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


def _store_path() -> Path:
    home = os.environ.get("CODEAGENT_HOME") or os.path.join(os.path.expanduser("~"), ".codeagent")
    return Path(home) / "trusted_folders.json"


def _load() -> list:
    try:
        data = json.loads(_store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [p for p in data if isinstance(p, str)] if isinstance(data, list) else []


def is_trusted(folder: str) -> bool:
    return os.path.realpath(folder) in _load()


def trust(folder: str) -> None:
    real = os.path.realpath(folder)
    folders = _load()
    if real not in folders:
        folders.append(real)
        path = _store_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(folders, indent=2), encoding="utf-8")
