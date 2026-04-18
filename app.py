from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from src.config import DEFAULT_OUTPUT_DIR, SUPPORTED_EXTENSIONS
from src.pipeline import AppSettings, process_file


st.set_page_config(page_title="Local Transcription Studio", layout="wide")


def _save_uploaded_file(uploaded_file, destination: Path) -> Path:
    destination.write_bytes(uploaded_file.getbuffer())
    return destination


def _display_outputs(result) -> None:
    st.success(f"Finished: {result.input_file.name}")
    st.write(f"Detected language: `{result.detected_language}`")
    st.write(f"Transcript segments: `{len(result.segments)}`")
    st.write(f"Diarization enabled: `{result.diarization_enabled}`")
    if result.speaker_count is not None:
        st.write(f"Estimated speakers: `{result.speaker_count}`")
    for warning in result.warnings:
        st.warning(warning)

    transcript_tab, timestamps_tab, srt_tab, json_tab = st.tabs(
        ["Plain Text", "Timestamped", "SRT", "JSON"]
    )

    with transcript_tab:
        st.text_area("Transcript", result.plain_text, height=300)
        st.download_button(
            "Download TXT",
            result.plain_text,
            file_name=result.output_files["plain_text"].name,
            mime="text/plain",
        )

    with timestamps_tab:
        st.text_area("Timestamped Transcript", result.timestamped_text, height=300)
        st.download_button(
            "Download Timestamped TXT",
            result.timestamped_text,
            file_name=result.output_files["timestamped_text"].name,
            mime="text/plain",
        )

    with srt_tab:
        st.text_area("SRT", result.srt_text, height=300)
        st.download_button(
            "Download SRT",
            result.srt_text,
            file_name=result.output_files["srt"].name,
            mime="application/x-subrip",
        )

    with json_tab:
        st.json(result.as_dict())
        st.download_button(
            "Download JSON",
            result.json_text,
            file_name=result.output_files["json"].name,
            mime="application/json",
        )


def main() -> None:
    st.title("Local Transcription Studio")
    st.caption(
        "Free local transcription for audio and video using faster-whisper, with optional local speaker diarization via pyannote."
    )

    with st.sidebar:
        st.header("Settings")
        model_name = st.selectbox(
            "Whisper model",
            ["small", "medium", "large-v3", "turbo"],
            index=1,
            help="`medium` is a good CPU default. `large-v3` is more accurate but heavier.",
        )
        device = st.selectbox("Device", ["auto", "cpu", "cuda"], index=0)
        compute_type = st.selectbox(
            "Compute type",
            ["auto", "int8", "float16", "int8_float16", "float32"],
            index=0,
        )
        language = st.text_input(
            "Language override (optional)",
            value="",
            help="Leave blank for auto-detection. Examples: `en`, `zh`.",
        )
        enable_diarization = st.checkbox(
            "Enable speaker diarization",
            value=False,
            help="If diarization is unavailable, the app will automatically continue with transcription only.",
        )
        hf_token = st.text_input(
            "Hugging Face token (optional)",
            type="password",
            help="Needed for the first diarization model download. The pipeline still runs locally after download.",
        )
        min_speakers = st.number_input("Min speakers", min_value=1, max_value=20, value=1)
        max_speakers = st.number_input("Max speakers", min_value=1, max_value=20, value=4)

    uploaded_files = st.file_uploader(
        "Upload audio or video files",
        type=SUPPORTED_EXTENSIONS,
        accept_multiple_files=True,
    )

    output_dir = st.text_input("Output folder", value=str(DEFAULT_OUTPUT_DIR))
    run_button = st.button("Start Transcription", type="primary", disabled=not uploaded_files)

    st.info(
        "Recommended MVP path: start with transcription only, then enable diarization after the basic setup works."
    )

    if run_button and uploaded_files:
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        for uploaded_file in uploaded_files:
            status = st.empty()
            progress_bar = st.progress(0)

            def on_progress(progress_value: float, message: str) -> None:
                bounded = max(0.0, min(progress_value, 1.0))
                status.write(message)
                progress_bar.progress(int(bounded * 100))

            with tempfile.TemporaryDirectory() as temp_dir:
                temp_input_path = Path(temp_dir) / uploaded_file.name
                _save_uploaded_file(uploaded_file, temp_input_path)

                settings = AppSettings(
                    whisper_model=model_name,
                    device=device,
                    compute_type=compute_type,
                    language=language.strip() or None,
                    enable_diarization=enable_diarization,
                    hf_token=hf_token.strip() or None,
                    min_speakers=int(min_speakers),
                    max_speakers=int(max_speakers),
                )

                try:
                    result = process_file(
                        input_path=temp_input_path,
                        output_dir=Path(output_dir),
                        settings=settings,
                        progress_callback=on_progress,
                    )
                except Exception as exc:
                    progress_bar.progress(0)
                    status.error(f"Failed on {uploaded_file.name}: {exc}")
                    continue

            progress_bar.progress(100)
            status.success(f"Saved outputs to {result.output_directory}")
            _display_outputs(result)


if __name__ == "__main__":
    main()
