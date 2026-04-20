from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class WordInfo:
    start: float
    end: float
    word: str
    probability: float | None = None
    speaker: str | None = None


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str
    speaker: str | None = None
    words: list[WordInfo] = field(default_factory=list)


@dataclass
class SpeakerTurn:
    start: float
    end: float
    speaker: str


@dataclass
class ProcessingResult:
    input_file: Path
    output_directory: Path
    detected_language: str
    segments: list[TranscriptSegment]
    diarization: list[SpeakerTurn]
    plain_text: str
    timestamped_text: str
    srt_text: str
    json_text: str
    output_files: dict[str, Path]
    corrected_text: str | None = None
    corrected_timestamped_text: str | None = None
    warnings: list[str] = field(default_factory=list)
    diarization_enabled: bool = False

    @property
    def speaker_count(self) -> int | None:
        speakers = {turn.speaker for turn in self.diarization}
        return len(speakers) if speakers else None

    def as_dict(self) -> dict:
        return {
            "input_file": str(self.input_file),
            "output_directory": str(self.output_directory),
            "detected_language": self.detected_language,
            "speaker_count": self.speaker_count,
            "segments": [asdict(segment) for segment in self.segments],
            "diarization": [asdict(turn) for turn in self.diarization],
            "plain_text": self.plain_text,
            "timestamped_text": self.timestamped_text,
            "srt_text": self.srt_text,
            "corrected_text": self.corrected_text,
            "corrected_timestamped_text": self.corrected_timestamped_text,
            "warnings": self.warnings,
            "diarization_enabled": self.diarization_enabled,
        }
