from __future__ import annotations

import re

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


def parse_glossary_text(glossary_text: str | None) -> tuple[list[tuple[str, str]], list[str]]:
    if not glossary_text:
        return [], []

    rules: list[tuple[str, str]] = []
    warnings: list[str] = []

    for index, raw_line in enumerate(glossary_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        if "=>" not in line:
            warnings.append(
                f"Glossary line {index} was ignored because it does not use `source => target` format."
            )
            continue

        source, target = [part.strip() for part in line.split("=>", 1)]
        if not source or not target:
            warnings.append(
                f"Glossary line {index} was ignored because the source or target was empty."
            )
            continue

        rules.append((source, target))

    rules.sort(key=lambda item: len(item[0]), reverse=True)
    return rules, warnings


def _apply_glossary(text: str, glossary_rules: list[tuple[str, str]]) -> str:
    updated = text
    for source, target in glossary_rules:
        if re.fullmatch(r"[\w-]+(?:\s+[\w-]+)*", source):
            pattern = re.compile(rf"\b{re.escape(source)}\b", flags=re.IGNORECASE)
            updated = pattern.sub(target, updated)
        else:
            updated = updated.replace(source, target)
    return updated


def _build_speaker_name_map(segments: list[TranscriptSegment]) -> dict[str, str]:
    label_map: dict[str, str] = {}
    speaker_index = 1

    for segment in segments:
        if not segment.speaker:
            continue
        if segment.speaker not in label_map:
            label_map[segment.speaker] = f"Speaker {speaker_index}"
            speaker_index += 1

    return label_map


def build_corrected_text(
    segments: list[TranscriptSegment], glossary_rules: list[tuple[str, str]]
) -> str | None:
    speaker_name_map = _build_speaker_name_map(segments)
    has_speaker_labels = bool(speaker_name_map)
    has_glossary = bool(glossary_rules)

    if not has_speaker_labels and not has_glossary:
        return None

    lines: list[str] = []
    for segment in segments:
        corrected_text = _apply_glossary(segment.text, glossary_rules)
        if segment.speaker and segment.speaker in speaker_name_map:
            lines.append(f"{speaker_name_map[segment.speaker]}: {corrected_text}")
        else:
            lines.append(corrected_text)

    return "\n".join(line for line in lines if line).strip()


def build_corrected_timestamped_text(
    segments: list[TranscriptSegment], glossary_rules: list[tuple[str, str]]
) -> str | None:
    speaker_name_map = _build_speaker_name_map(segments)
    has_speaker_labels = bool(speaker_name_map)
    has_glossary = bool(glossary_rules)

    if not has_speaker_labels and not has_glossary:
        return None

    lines: list[str] = []
    for segment in segments:
        corrected_text = _apply_glossary(segment.text, glossary_rules)
        timestamp = _format_timestamp(segment.start)
        if segment.speaker and segment.speaker in speaker_name_map:
            lines.append(f"[{timestamp}] {speaker_name_map[segment.speaker]}: {corrected_text}")
        else:
            lines.append(f"[{timestamp}] {corrected_text}")

    return "\n".join(line for line in lines if line).strip()
