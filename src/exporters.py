from __future__ import annotations

import json
from pathlib import Path

from src.models import ProcessingResult


def export_result(result: ProcessingResult) -> dict[str, Path]:
    plain_text_path = result.output_directory / "plain.txt"
    timestamped_path = result.output_directory / "timestamped.txt"
    srt_path = result.output_directory / "subtitles.srt"
    json_path = result.output_directory / "result.json"

    plain_text_path.write_text(result.plain_text, encoding="utf-8")
    timestamped_path.write_text(result.timestamped_text, encoding="utf-8")
    srt_path.write_text(result.srt_text, encoding="utf-8")
    json_path.write_text(json.dumps(result.as_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    output_files = {
        "plain_text": plain_text_path,
        "timestamped_text": timestamped_path,
        "srt": srt_path,
        "json": json_path,
    }

    if result.corrected_text is not None:
        corrected_text_path = result.output_directory / "corrected.txt"
        corrected_text_path.write_text(result.corrected_text, encoding="utf-8")
        output_files["corrected_text"] = corrected_text_path

    if result.corrected_timestamped_text is not None:
        corrected_timestamped_path = result.output_directory / "corrected_timestamped.txt"
        corrected_timestamped_path.write_text(result.corrected_timestamped_text, encoding="utf-8")
        output_files["corrected_timestamped_text"] = corrected_timestamped_path

    return output_files
