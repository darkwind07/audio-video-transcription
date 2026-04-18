from __future__ import annotations

from pathlib import Path

import av
import soundfile as sf

from src.config import DEFAULT_SAMPLE_RATE


def extract_audio_to_wav(
    input_path: Path,
    output_path: Path,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> Path:
    container = av.open(str(input_path))

    try:
        audio_stream = next(stream for stream in container.streams if stream.type == "audio")
    except StopIteration as exc:
        raise ValueError(f"No audio stream found in {input_path.name}") from exc

    resampler = av.audio.resampler.AudioResampler(format="s16", layout="mono", rate=sample_rate)

    with sf.SoundFile(
        str(output_path),
        mode="w",
        samplerate=sample_rate,
        channels=1,
        subtype="PCM_16",
    ) as wav_file:
        for frame in container.decode(audio_stream):
            resampled = resampler.resample(frame)
            frames = resampled if isinstance(resampled, list) else [resampled]

            for item in frames:
                if item is None:
                    continue
                array = item.to_ndarray()
                if array.ndim == 2:
                    array = array.T
                wav_file.write(array)

    return output_path
