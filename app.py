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

    tab_labels = ["Plain Text", "Timestamped"]
    if result.corrected_text is not None:
        tab_labels.append("Corrected")
    if result.corrected_timestamped_text is not None:
        tab_labels.append("Corrected Timestamped")
    tab_labels.extend(["SRT", "JSON"])
    tabs = st.tabs(tab_labels)
    tab_index = 0

    with tabs[tab_index]:
        st.text_area("Transcript", result.plain_text, height=300)
        st.download_button(
            "Download TXT",
            result.plain_text,
            file_name=result.output_files["plain_text"].name,
            mime="text/plain",
        )
    tab_index += 1

    with tabs[tab_index]:
        st.text_area("Timestamped Transcript", result.timestamped_text, height=300)
        st.download_button(
            "Download Timestamped TXT",
            result.timestamped_text,
            file_name=result.output_files["timestamped_text"].name,
            mime="text/plain",
        )
    tab_index += 1

    if result.corrected_text is not None:
        with tabs[tab_index]:
            st.text_area("Corrected Transcript", result.corrected_text, height=300)
            st.download_button(
                "Download Corrected TXT",
                result.corrected_text,
                file_name=result.output_files["corrected_text"].name,
                mime="text/plain",
            )
        tab_index += 1

    if result.corrected_timestamped_text is not None:
        with tabs[tab_index]:
            st.text_area("Corrected Timestamped Transcript", result.corrected_timestamped_text, height=300)
            st.download_button(
                "Download Corrected Timestamped TXT",
                result.corrected_timestamped_text,
                file_name=result.output_files["corrected_timestamped_text"].name,
                mime="text/plain",
            )
        tab_index += 1

    with tabs[tab_index]:
        st.text_area("SRT", result.srt_text, height=300)
        st.download_button(
            "Download SRT",
            result.srt_text,
            file_name=result.output_files["srt"].name,
            mime="application/x-subrip",
        )
    tab_index += 1

    with tabs[tab_index]:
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

    st.subheader("1. Input Source")
    local_file_paths_text = st.text_area(
        "Local file paths (primary)",
        value="",
        height=120,
        help="Enter one local file path per line. This is the preferred workflow.",
        placeholder=r"C:\media\meeting1.mp4" + "\n" + r"C:\media\call.wav",
    )
    uploaded_files = st.file_uploader(
        "Upload audio or video files (fallback)",
        type=SUPPORTED_EXTENSIONS,
        accept_multiple_files=True,
    )

    st.subheader("2. Settings")
    with st.sidebar:
        st.header("Transcription Settings")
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
        st.header("Diarization Settings")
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
        st.header("Glossary / Custom Terms")
        glossary_text = st.text_area(
            "Glossary rules",
            value="",
            height=140,
            help="Use one rule per line in `source => target` format. Corrections only affect separate corrected outputs.",
            placeholder="Open A I => OpenAI\npie anote => pyannote",
        )
        st.header("Output Info")
        output_dir = st.text_input("Output folder", value=str(DEFAULT_OUTPUT_DIR))

    local_input_paths: list[Path] = []
    local_path_errors: list[str] = []
    for raw_line in local_file_paths_text.splitlines():
        candidate = raw_line.strip().strip('"')
        if not candidate:
            continue
        path = Path(candidate)
        if not path.exists():
            local_path_errors.append(f"Local path not found: {candidate}")
            continue
        if path.suffix.lower().lstrip(".") not in SUPPORTED_EXTENSIONS:
            local_path_errors.append(f"Unsupported file type: {candidate}")
            continue
        local_input_paths.append(path)

    if local_path_errors:
        for error in local_path_errors:
            st.warning(error)

    has_any_input = bool(local_input_paths or uploaded_files)
    run_button = st.button("Start Transcription", type="primary", disabled=not has_any_input)

    st.info(
        "Preferred workflow: paste local file paths first. Upload remains available as a fallback."
    )

    if run_button and has_any_input:
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        settings = AppSettings(
            whisper_model=model_name,
            device=device,
            compute_type=compute_type,
            language=language.strip() or None,
            enable_diarization=enable_diarization,
            hf_token=hf_token.strip() or None,
            min_speakers=int(min_speakers),
            max_speakers=int(max_speakers),
            glossary_text=glossary_text.strip() or None,
        )

        for input_path in local_input_paths:
            status = st.empty()
            progress_bar = st.progress(0)

            def on_progress(progress_value: float, message: str) -> None:
                bounded = max(0.0, min(progress_value, 1.0))
                status.write(message)
                progress_bar.progress(int(bounded * 100))

            try:
                result = process_file(
                    input_path=input_path,
                    output_dir=Path(output_dir),
                    settings=settings,
                    progress_callback=on_progress,
                )
            except Exception as exc:
                progress_bar.progress(0)
                status.error(f"Failed on {input_path.name}: {exc}")
                continue

            progress_bar.progress(100)
            status.success(f"Saved outputs to {result.output_directory}")
            _display_outputs(result)

        for uploaded_file in uploaded_files or []:
            status = st.empty()
            progress_bar = st.progress(0)

            def on_progress(progress_value: float, message: str) -> None:
                bounded = max(0.0, min(progress_value, 1.0))
                status.write(message)
                progress_bar.progress(int(bounded * 100))

            with tempfile.TemporaryDirectory() as temp_dir:
                temp_input_path = Path(temp_dir) / uploaded_file.name
                _save_uploaded_file(uploaded_file, temp_input_path)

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
