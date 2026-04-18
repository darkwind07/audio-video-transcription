from __future__ import annotations

import os
from pathlib import Path

from faster_whisper import WhisperModel

from src.models import TranscriptSegment, WordInfo


_MODEL_CACHE: dict[tuple[str, str, str], WhisperModel] = {}


def _resolve_runtime(device: str, compute_type: str) -> tuple[str, str]:
    resolved_device = device
    if resolved_device == "auto":
        try:
            import torch

            resolved_device = "cuda" if torch.cuda.is_available() else "cpu"
        except Exception:
            resolved_device = "cpu"

    resolved_compute = compute_type
    if resolved_compute == "auto":
        resolved_compute = "float16" if resolved_device == "cuda" else "int8"
    elif resolved_device == "cpu" and resolved_compute in {"float16", "int8_float16"}:
        resolved_compute = "int8"

    return resolved_device, resolved_compute


def load_whisper_model(model_name: str, device: str, compute_type: str) -> WhisperModel:
    resolved_device, resolved_compute = _resolve_runtime(device, compute_type)
    cache_key = (model_name, resolved_device, resolved_compute)

    if cache_key not in _MODEL_CACHE:
        _MODEL_CACHE[cache_key] = WhisperModel(
            model_name,
            device=resolved_device,
            compute_type=resolved_compute,
            cpu_threads=max(2, os.cpu_count() or 4),
        )
    return _MODEL_CACHE[cache_key]


def transcribe_audio(
    audio_path: Path,
    model_name: str,
    device: str,
    compute_type: str,
    language: str | None,
    progress_callback,
) -> tuple[list[TranscriptSegment], str]:
    progress_callback(0.25, "Loading transcription model...")
    model = load_whisper_model(model_name=model_name, device=device, compute_type=compute_type)

    progress_callback(0.35, "Running transcription...")
    segments_iter, info = model.transcribe(
        str(audio_path),
        language=language,
        task="transcribe",
        beam_size=5,
        vad_filter=True,
        word_timestamps=True,
        condition_on_previous_text=False,
    )

    duration = info.duration or 0.0
    results: list[TranscriptSegment] = []

    for segment in segments_iter:
        words = [
            WordInfo(
                start=word.start,
                end=word.end,
                word=word.word,
                probability=getattr(word, "probability", None),
            )
            for word in (segment.words or [])
            if word.start is not None and word.end is not None
        ]
        results.append(
            TranscriptSegment(
                start=segment.start,
                end=segment.end,
                text=segment.text.strip(),
                words=words,
            )
        )
        if duration:
            stage_progress = 0.35 + (min(segment.end, duration) / duration) * 0.35
            progress_callback(stage_progress, f"Transcribing... {segment.end:,.1f}s processed")

    detected_language = language or info.language or "unknown"
    return results, detected_language
