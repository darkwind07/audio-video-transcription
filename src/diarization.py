from __future__ import annotations

import os
from pathlib import Path

from src.models import SpeakerTurn


def check_diarization_requirements(hf_token: str | None) -> list[str]:
    issues: list[str] = []
    token = hf_token or os.getenv("HF_TOKEN")
    if not token:
        issues.append(
            "No Hugging Face token was provided. Diarization will be skipped until a token is configured."
        )

    try:
        import pyannote.audio  # noqa: F401
    except Exception as exc:
        issues.append(
            f"pyannote.audio could not be imported on this machine: {exc}. Diarization will be skipped."
        )

    try:
        import torch  # noqa: F401
    except Exception as exc:
        issues.append(f"PyTorch could not be imported: {exc}. Diarization will be skipped.")

    return issues


def run_diarization(
    audio_path: Path,
    device: str,
    hf_token: str | None,
    min_speakers: int | None,
    max_speakers: int | None,
    progress_callback,
) -> list[SpeakerTurn]:
    token = hf_token or os.getenv("HF_TOKEN")
    if not token:
        raise ValueError(
            "Speaker diarization needs a Hugging Face token for the first model download."
        )

    progress_callback(0.72, "Loading diarization pipeline...")

    import torch
    import soundfile as sf
    from pyannote.audio import Pipeline

    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-community-1",
        token=token,
    )

    resolved_device = device
    if resolved_device == "auto":
        resolved_device = "cuda" if torch.cuda.is_available() else "cpu"

    if resolved_device == "cuda" and torch.cuda.is_available():
        pipeline.to(torch.device("cuda"))

    diarization_kwargs = {}
    if min_speakers:
        diarization_kwargs["min_speakers"] = min_speakers
    if max_speakers:
        diarization_kwargs["max_speakers"] = max_speakers

    progress_callback(0.78, "Running speaker diarization...")
    waveform, sample_rate = sf.read(str(audio_path), always_2d=True)
    waveform_tensor = torch.from_numpy(waveform.T).float()
    output = pipeline(
        {"waveform": waveform_tensor, "sample_rate": sample_rate},
        **diarization_kwargs,
    )

    annotation = getattr(output, "exclusive_speaker_diarization", None) or getattr(
        output, "speaker_diarization", output
    )

    turns: list[SpeakerTurn] = []
    for turn, _, speaker in annotation.itertracks(yield_label=True):
        turns.append(
            SpeakerTurn(
                start=float(turn.start),
                end=float(turn.end),
                speaker=str(speaker),
            )
        )

    progress_callback(0.88, "Reconciling speaker labels...")
    return turns
