from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from src.audio_processing import extract_audio_to_wav
from src.config import DEFAULT_SAMPLE_RATE
from src.diarization import check_diarization_requirements, run_diarization
from src.exporters import export_result
from src.file_handler import build_output_directory
from src.models import ProcessingResult
from src.postprocessing import (
    assign_speakers,
    build_corrected_text,
    build_corrected_timestamped_text,
    build_plain_text,
    build_srt,
    build_timestamped_text,
    parse_glossary_text,
)
from src.transcription import transcribe_audio


@dataclass
class AppSettings:
    whisper_model: str = "medium"
    device: str = "auto"
    compute_type: str = "auto"
    language: str | None = None
    enable_diarization: bool = False
    hf_token: str | None = None
    min_speakers: int | None = 1
    max_speakers: int | None = 4
    glossary_text: str | None = None


def _default_progress_callback(progress_value: float, message: str) -> None:
    return None


def process_file(
    input_path: Path,
    output_dir: Path,
    settings: AppSettings,
    progress_callback=None,
) -> ProcessingResult:
    callback = progress_callback or _default_progress_callback
    warnings: list[str] = []

    callback(0.05, f"Preparing {input_path.name}...")
    per_file_output_dir = build_output_directory(output_dir, input_path)
    wav_path = per_file_output_dir / "audio.wav"
    glossary_rules, glossary_warnings = parse_glossary_text(settings.glossary_text)
    warnings.extend(glossary_warnings)

    callback(0.12, "Extracting audio...")
    extract_audio_to_wav(input_path, wav_path, sample_rate=DEFAULT_SAMPLE_RATE)

    segments, detected_language = transcribe_audio(
        audio_path=wav_path,
        model_name=settings.whisper_model,
        device=settings.device,
        compute_type=settings.compute_type,
        language=settings.language,
        progress_callback=callback,
    )

    diarization = []
    diarization_enabled = False
    if settings.enable_diarization:
        requirement_issues = check_diarization_requirements(settings.hf_token)
        if requirement_issues:
            warnings.extend(requirement_issues)
            callback(0.78, "Diarization disabled automatically. Continuing with transcription only...")
        else:
            try:
                diarization = run_diarization(
                    audio_path=wav_path,
                    device=settings.device,
                    hf_token=settings.hf_token,
                    min_speakers=settings.min_speakers,
                    max_speakers=settings.max_speakers,
                    progress_callback=callback,
                )
                segments = assign_speakers(segments, diarization)
                diarization_enabled = True
            except Exception as exc:
                warnings.append(
                    f"Diarization failed and was disabled for this file: {exc}. "
                    "Transcription outputs were still generated."
                )
                callback(0.88, "Diarization failed. Continuing with transcription only...")

    callback(0.92, "Building exports...")
    plain_text = build_plain_text(segments)
    timestamped_text = build_timestamped_text(segments)
    srt_text = build_srt(segments)
    corrected_text = build_corrected_text(segments, glossary_rules)
    corrected_timestamped_text = build_corrected_timestamped_text(segments, glossary_rules)

    result = ProcessingResult(
        input_file=input_path,
        output_directory=per_file_output_dir,
        detected_language=detected_language,
        segments=segments,
        diarization=diarization,
        plain_text=plain_text,
        timestamped_text=timestamped_text,
        srt_text=srt_text,
        corrected_text=corrected_text,
        corrected_timestamped_text=corrected_timestamped_text,
        json_text=json.dumps(
            {
                "input_file": str(input_path),
                "detected_language": detected_language,
                "segments": [segment.__dict__ for segment in segments],
                "diarization": [turn.__dict__ for turn in diarization],
                "corrected_text": corrected_text,
                "corrected_timestamped_text": corrected_timestamped_text,
            },
            indent=2,
            ensure_ascii=False,
            default=lambda value: value.__dict__,
        ),
        output_files={},
        warnings=warnings,
        diarization_enabled=diarization_enabled,
    )

    result.output_files = export_result(result)
    callback(1.0, "Done.")
    return result
