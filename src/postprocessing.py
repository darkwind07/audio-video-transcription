from __future__ import annotations

from src.models import SpeakerTurn, TranscriptSegment


def _format_timestamp(seconds: float, srt_style: bool = False) -> str:
    total_ms = max(0, int(round(seconds * 1000)))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, milliseconds = divmod(remainder, 1000)
    separator = "," if srt_style else "."
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{separator}{milliseconds:03d}"


def _overlap(start_a: float, end_a: float, start_b: float, end_b: float) -> float:
    return max(0.0, min(end_a, end_b) - max(start_a, start_b))


def assign_speakers(
    segments: list[TranscriptSegment], speaker_turns: list[SpeakerTurn]
) -> list[TranscriptSegment]:
    if not speaker_turns:
        return segments

    for segment in segments:
        best_speaker = None
        best_overlap = 0.0

        for turn in speaker_turns:
            overlap = _overlap(segment.start, segment.end, turn.start, turn.end)
            if overlap > best_overlap:
                best_overlap = overlap
                best_speaker = turn.speaker

        segment.speaker = best_speaker

        if segment.words:
            for word in segment.words:
                best_word_speaker = None
                best_word_overlap = 0.0
                for turn in speaker_turns:
                    overlap = _overlap(word.start, word.end, turn.start, turn.end)
                    if overlap > best_word_overlap:
                        best_word_overlap = overlap
                        best_word_speaker = turn.speaker
                word.speaker = best_word_speaker or best_speaker

    return segments


def build_plain_text(segments: list[TranscriptSegment]) -> str:
    return "\n".join(segment.text for segment in segments if segment.text).strip()


def build_timestamped_text(segments: list[TranscriptSegment]) -> str:
    lines: list[str] = []
    for segment in segments:
        speaker_prefix = f"[{segment.speaker}] " if segment.speaker else ""
        lines.append(
            f"[{_format_timestamp(segment.start)} -> {_format_timestamp(segment.end)}] "
            f"{speaker_prefix}{segment.text}"
        )
    return "\n".join(lines).strip()


def build_srt(segments: list[TranscriptSegment]) -> str:
    blocks: list[str] = []
    for index, segment in enumerate(segments, start=1):
        speaker_prefix = f"[{segment.speaker}] " if segment.speaker else ""
        blocks.append(
            "\n".join(
                [
                    str(index),
                    f"{_format_timestamp(segment.start, srt_style=True)} --> "
                    f"{_format_timestamp(segment.end, srt_style=True)}",
                    f"{speaker_prefix}{segment.text}".strip(),
                ]
            )
        )
    return "\n\n".join(blocks).strip()
