"""Build a ChatModel from settings.

    PROVIDER=ollama (default)   MODEL=qwen3.5:9b   OLLAMA_HOST=http://localhost:11434

To add a backend: write a ChatModel subclass in this package and register it below.
"""

from __future__ import annotations

import os

from ..domain.ports import ChatModel
from .ollama_model import OllamaModel

# name -> (class, default model)
PROVIDERS = {
    "ollama": (OllamaModel, "qwen3.5:9b"),
}


def create_model(provider: str | None = None, model: str | None = None) -> ChatModel:
    provider = (provider or os.environ.get("PROVIDER", "ollama")).lower()
    if provider not in PROVIDERS:
        raise ValueError(f"unknown provider {provider!r}; choose from: {', '.join(PROVIDERS)}")
    cls, default_model = PROVIDERS[provider]
    return cls(model or os.environ.get("MODEL", default_model))
