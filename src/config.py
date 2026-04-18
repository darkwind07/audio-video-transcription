from __future__ import annotations

from pathlib import Path

SUPPORTED_EXTENSIONS = ["mp3", "wav", "m4a", "mp4", "mov", "mkv"]
DEFAULT_SAMPLE_RATE = 16_000
DEFAULT_OUTPUT_DIR = Path.cwd() / "outputs"
