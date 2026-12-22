"""A spinner shown while the model is working, so the terminal never looks frozen."""

from __future__ import annotations

import sys
import threading
import time

FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"


class Spinner:
    """Animates one line on stdout until stop(). Does nothing when stdout is not a terminal."""

    def __init__(self, label: str = "thinking", interval: float = 0.1, out=None):
        self._label = label
        self._interval = interval
        self._out = out or sys.stdout
        self._enabled = self._out.isatty()
        self._stop = threading.Event()
        self._thread = None

    def start(self, label: str | None = None) -> None:
        if not self._enabled or self._thread is not None:
            return
        if label is not None:
            self._label = label
        self._stop.clear()
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop animating and clear the line. Safe to call when not running."""
        if self._thread is None:
            return
        self._stop.set()
        self._thread.join()
        self._thread = None
        self._out.write("\r\033[K")
        self._out.flush()

    def _spin(self) -> None:
        i = 0
        while not self._stop.is_set():
            self._out.write(f"\r{FRAMES[i % len(FRAMES)]} {self._label}...")
            self._out.flush()
            i += 1
            time.sleep(self._interval)
