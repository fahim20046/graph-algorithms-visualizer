"""Shared test helpers."""

from __future__ import annotations

import os

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
SAMPLES = sorted(name for name in os.listdir(DATA_DIR) if name.endswith(".txt"))


def sample_text(name: str) -> str:
    with open(os.path.join(DATA_DIR, name), encoding="utf-8") as handle:
        return handle.read()
