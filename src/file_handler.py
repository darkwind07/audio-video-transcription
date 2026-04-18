from __future__ import annotations

import re
from pathlib import Path


def slugify_filename(filename: str) -> str:
    stem = Path(filename).stem.strip().lower()
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", stem)
    return slug.strip("-") or "transcript"


def build_output_directory(output_root: Path, input_path: Path) -> Path:
    target = output_root / slugify_filename(input_path.name)
    target.mkdir(parents=True, exist_ok=True)
    return target
