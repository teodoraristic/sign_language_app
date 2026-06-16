"""
reference.py

Loads the reference handshapes (average 21-point landmark per letter) from the
JSON produced by scripts/build_reference_handshapes.py. The UI uses them to
draw the "Target handshape" skeleton on the Practice screen.

The coordinates are normalized the same way as the features (relative to the
wrist, scaled), so the UI just maps them onto its own canvas.
"""

import json

import numpy as np

import config


class ReferenceHandshapes:
    """Lazy loader of the reference landmarks per letter."""

    def __init__(self, path=config.REFERENCE_LANDMARKS_PATH):
        self._path = path
        self._data: dict[str, np.ndarray] | None = None

    def _ensure_loaded(self) -> dict[str, np.ndarray]:
        if self._data is None:
            if not self._path.exists():
                raise FileNotFoundError(
                    f"Reference handshapes not found: {self._path}\n"
                    "Run: python scripts/build_reference_handshapes.py"
                )
            with open(self._path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self._data = {k: np.array(v, dtype=np.float32) for k, v in raw.items()}
        return self._data

    def get(self, letter: str) -> np.ndarray | None:
        """Returns a (21, 2) array for the letter or None if absent (e.g. J, Z)."""
        return self._ensure_loaded().get(letter.upper())

    def available(self) -> list[str]:
        """List of letters for which a reference exists."""
        return sorted(self._ensure_loaded().keys())
