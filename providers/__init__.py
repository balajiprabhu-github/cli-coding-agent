"""Model providers: one small interface, many possible backends.

Right now only Ollama (local models) is wired up. Settings via env vars:

    PROVIDER=ollama (default)   MODEL=qwen3.5:9b   OLLAMA_HOST=http://localhost:11434

To add a backend later: create `<name>_provider.py` with a Provider subclass
(see ollama_provider.py), then register it in PROVIDERS below.
"""

from __future__ import annotations

import os

from .base import Provider
from .ollama_provider import OllamaProvider

# name -> (class, default model)
PROVIDERS = {
    "ollama": (OllamaProvider, "qwen3.5:9b"),
}


def get_provider(name: str | None = None, model: str | None = None) -> Provider:
    """Build a provider from arguments, falling back to PROVIDER / MODEL env vars."""
    name = (name or os.environ.get("PROVIDER", "ollama")).lower()
    if name not in PROVIDERS:
        raise ValueError(f"unknown provider {name!r}; choose from: {', '.join(PROVIDERS)}")
    cls, default_model = PROVIDERS[name]
    return cls(model or os.environ.get("MODEL", default_model))
