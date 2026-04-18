from __future__ import annotations

import argparse
from pathlib import Path

from src.pipeline import AppSettings, process_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local audio/video transcription tool")
    parser.add_argument("input_file", help="Path to an audio or video file")
    parser.add_argument("--output-dir", default="outputs", help="Directory to store exports")
    parser.add_argument("--model", default="medium", help="Whisper model name")
    parser.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    parser.add_argument(
        "--compute-type",
        default="auto",
        choices=["auto", "int8", "float16", "int8_float16", "float32"],
    )
    parser.add_argument("--language", default=None, help="Language override such as en or zh")
    parser.add_argument("--diarization", action="store_true", help="Enable speaker diarization")
    parser.add_argument("--hf-token", default=None, help="Hugging Face token for diarization")
    parser.add_argument("--min-speakers", type=int, default=1)
    parser.add_argument("--max-speakers", type=int, default=4)
    return parser


def main() -> None:
    args = build_parser().parse_args()

    def on_progress(progress_value: float, message: str) -> None:
        percentage = int(max(0.0, min(progress_value, 1.0)) * 100)
        print(f"[{percentage:>3}%] {message}")

    settings = AppSettings(
        whisper_model=args.model,
        device=args.device,
        compute_type=args.compute_type,
        language=args.language,
        enable_diarization=args.diarization,
        hf_token=args.hf_token,
        min_speakers=args.min_speakers,
        max_speakers=args.max_speakers,
    )

    result = process_file(
        input_path=Path(args.input_file),
        output_dir=Path(args.output_dir),
        settings=settings,
        progress_callback=on_progress,
    )

    print(f"Completed: {result.input_file.name}")
    print(f"Outputs written to: {result.output_directory}")


if __name__ == "__main__":
    main()
