# Local Transcription Studio

Free local transcription for Windows, built with Python, Streamlit, `faster-whisper`, and optional `pyannote.audio` speaker diarization.

## How to launch
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py

## Full project tree

```text
AudioVideoTranscribing/
|-- app.py
|-- README.md
|-- requirements.txt
`-- src/
    |-- __init__.py
    |-- audio_processing.py
    |-- cli.py
    |-- config.py
    |-- diarization.py
    |-- exporters.py
    |-- file_handler.py
    |-- models.py
    |-- pipeline.py
    |-- postprocessing.py
    `-- transcription.py
```

## File-by-file role

- `app.py`
  - Streamlit UI for upload, settings, progress display, warnings, and downloads.
- `README.md`
  - Setup guide, design notes, validation steps, and operational caveats.
- `requirements.txt`
  - Python dependencies for transcription, audio decoding, UI, and optional diarization.
- `src/__init__.py`
  - Marks `src` as a Python package.
- `src/audio_processing.py`
  - Extracts and converts audio from audio or video inputs into mono 16 kHz WAV.
- `src/cli.py`
  - Minimal command-line entry point for processing a single file without the UI.
- `src/config.py`
  - Shared constants such as supported formats, sample rate, and default output folder.
- `src/diarization.py`
  - Checks diarization prerequisites and runs the local pyannote speaker diarization pipeline.
- `src/exporters.py`
  - Writes plain text, timestamped text, SRT, and JSON output files.
- `src/file_handler.py`
  - Creates safe output folder names for each processed file.
- `src/models.py`
  - Data structures for transcript segments, words, speaker turns, and processing results.
- `src/pipeline.py`
  - Main orchestration layer for extraction, transcription, optional diarization, fallback handling, and export.
- `src/postprocessing.py`
  - Assigns speakers to segments and builds plain text, timestamped text, and SRT output.
- `src/transcription.py`
  - Loads the `faster-whisper` model, resolves CPU/GPU settings, and runs transcription.

## What this MVP does

- Supports audio and video files: `mp3`, `wav`, `m4a`, `mp4`, `mov`, `mkv`
- Extracts audio automatically from video
- Produces:
  - plain text transcript
  - timestamped transcript
  - `.srt` subtitle file
  - `.json` structured output
- Supports multilingual transcription, including English and Chinese
- Offers optional speaker diarization
- Shows progress in the UI
- Handles long files without loading the full source file into memory during extraction
- Supports multiple files in one UI run

## Recommended free/offline approach

### Transcription

Use `faster-whisper` with a multilingual Whisper model.

Why:

- free and open source
- runs locally on Windows
- supports multilingual speech and mixed-language audio
- faster and lighter than the original Whisper Python package
- works well for long recordings because Whisper processes audio in windows internally

Recommended model choices:

- `medium`: best default for CPU users
- `large-v3`: better accuracy, heavier on RAM/VRAM
- `small`: fastest lightweight option with lower accuracy

### Speaker diarization

Use `pyannote/speaker-diarization-community-1` through `pyannote.audio`.

Why:

- free for local use
- strong open-source diarization quality
- supports offline local inference after the model is downloaded
- integrates well with timestamp reconciliation

Important trade-off:

- diarization is the most fragile part on Windows
- it may require a one-time Hugging Face token and heavier dependencies
- transcription-only mode is the easiest starting point

## What already works, what is optional, what may fail on Windows

### Works in the MVP

- local file upload and sequential multi-file processing
- audio extraction from supported audio and video formats
- multilingual transcription with `faster-whisper`
- plain text export
- timestamped transcript export
- SRT subtitle export
- JSON export
- progress updates in the UI and CLI
- automatic fallback to transcription-only mode when diarization is unavailable

### Optional

- speaker diarization
- Hugging Face token input for diarization model download
- CLI usage instead of the Streamlit UI
- GPU acceleration when CUDA is configured correctly

### May fail on Windows

- `pyannote.audio` installation or runtime import, depending on local PyTorch and audio backend setup
- first-time diarization model download if Hugging Face token or model access is not configured
- GPU execution if CUDA or cuDNN versions are incompatible

## Trade-offs

### Accuracy vs speed

- `small`: fastest, lowest accuracy
- `medium`: balanced MVP default
- `large-v3`: best accuracy in this project, slower and heavier

### CPU vs GPU

- CPU works and is simplest to set up
- NVIDIA GPU can speed up both transcription and diarization a lot
- GPU setup is more complex because of CUDA/cuDNN requirements

### Diarization quality vs simplicity

- `pyannote.audio` gives the best free local diarization among practical Python options
- setup is harder than plain transcription
- if diarization setup fails, the app still works for transcription and export

## Implementation details

### How speaker diarization is integrated with the transcript

1. The app always extracts audio to a mono 16 kHz WAV file first.
2. `faster-whisper` transcribes that WAV and returns transcript segments with start and end timestamps.
3. If diarization is enabled and available, `pyannote` returns speaker turns with start and end timestamps on the same audio timeline.
4. In `src/postprocessing.py`, each transcript segment is assigned the speaker whose diarization turn has the largest time overlap with that segment.
5. If word timestamps are present, the same overlap rule is also applied per word.
6. The timestamped text and SRT outputs then include the assigned speaker label, for example `[SPEAKER_00]`.

### What happens when diarization is unavailable

- the app does not stop the job
- `src/pipeline.py` checks prerequisites before diarization starts
- if token, imports, or runtime setup are missing, diarization is disabled automatically
- the app continues with transcription-only outputs
- a warning is shown in the UI and stored in the JSON result

### Long-file handling approach

#### Chunking strategy

- the current MVP does not manually split files into external chunks before transcription
- instead, it relies on Whisper's built-in windowed transcription over the extracted WAV
- this keeps the implementation simpler and avoids having to merge chunk offsets manually in the MVP

#### Memory considerations

- video is not loaded fully into memory
- `PyAV` decodes frames incrementally and writes a mono WAV stream to disk
- transcription reads from the generated WAV path
- this is much more stable for long recordings than loading the whole media file into RAM

#### Timestamp accuracy

- because the app uses one continuous extracted WAV file, transcript timestamps stay on a single global timeline
- diarization uses the same WAV file, so both systems reference the same timeline
- speaker assignment is based on overlap on that shared timeline, which avoids chunk-offset drift

### Graceful fallback design

- transcription is the primary path and should work even if diarization is never configured
- diarization is treated as an optional enhancement
- if the user enables diarization but token or imports are missing, `src/diarization.py` reports the issue
- `src/pipeline.py` converts that issue into a warning and continues processing
- if diarization crashes during runtime for one file, only diarization is disabled for that file; transcript outputs are still written

## Windows setup

### Step 1. Install Python

- install Python `3.10` or `3.11`
- during installation, enable `Add Python to PATH`
- after installation, open PowerShell and verify:

```powershell
python --version
```

If `python` is not found, try:

```powershell
py --version
```

### Step 2. Install FFmpeg

The transcription path uses bundled FFmpeg libraries through `PyAV`, but diarization-related audio backends on Windows are often more reliable when system FFmpeg is installed too.

Recommended approach:

1. Download a Windows FFmpeg build from the official FFmpeg site: [ffmpeg.org](https://ffmpeg.org/download.html)
2. Extract it to a folder such as `C:\ffmpeg`
3. Add `C:\ffmpeg\bin` to your system `PATH`
4. Open a new PowerShell window and verify:

```powershell
ffmpeg -version
```

### Step 3. Create the project virtual environment

From the project folder:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\activate
```

If your machine uses the Python launcher instead:

```powershell
py -m venv .venv
.venv\Scripts\activate
```

### Step 4. Upgrade pip

```powershell
python -m pip install --upgrade pip
```

### Step 5. Install dependencies

Install the project packages:

```powershell
pip install -r requirements.txt
```

If you want the safest CPU-first setup for Windows, install CPU-only PyTorch first, then reinstall project requirements:

```powershell
pip uninstall -y torch torchaudio torchvision
pip install torch torchaudio torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

### Step 6. Optional diarization setup

Only do this if you want speaker diarization.

1. Create a free account at Hugging Face
2. Create a Hugging Face access token
3. Visit the model page for `pyannote/speaker-diarization-community-1`
4. Accept the model conditions
5. Either paste the token into the Streamlit sidebar or set it in PowerShell:

```powershell
$env:HF_TOKEN="your_token_here"
```

### Step 7. Launch the app

From the project folder with the virtual environment active:

```powershell
streamlit run app.py
```

Open the local URL shown in the terminal, usually something like:

```text
http://localhost:8501
```

### Step 8. First recommended test run

- leave diarization off
- upload one short audio file
- choose model `medium`
- click `Start Transcription`
- confirm that output files appear in the `outputs` folder

## Windows setup

## CLI example

You can also run a single file from the terminal:

```powershell
python -m src.cli "C:\path\to\meeting.mp4" --output-dir ".\outputs" --model medium
```

Enable diarization:

```powershell
python -m src.cli "C:\path\to\meeting.mp4" --output-dir ".\outputs" --diarization --hf-token "your_token_here"
```

## Output files

Each processed file gets its own output folder containing:

- `plain.txt`
- `timestamped.txt`
- `subtitles.srt`
- `result.json`
- `audio.wav` temporary working copy for the pipeline

## Assumptions in this MVP

- no database
- no authentication
- local file processing only
- no background worker queue
- batch processing is sequential through the UI
- diarization speaker labels are generic (`SPEAKER_00`, `SPEAKER_01`)

## Validation checklist

### Basic transcription check

1. Launch the app
2. Keep diarization disabled
3. Upload one short audio file, around 10 to 30 seconds
4. Click `Start Transcription`
5. Confirm the app shows `Finished`
6. Confirm an output folder is created under `outputs`

### Verify transcript quality

1. Open `plain.txt`
2. Check that the text roughly matches the audio content
3. If language detection is wrong, rerun with a manual language override such as `en` or `zh`

### Verify timestamps

1. Open `timestamped.txt`
2. Check that each line has start and end times
3. Compare a few lines against the original audio or video playback

### Verify SRT export

1. Open `subtitles.srt`
2. Confirm it contains numbered subtitle blocks
3. Load the SRT in a media player if you want a visual subtitle check

### Verify diarization

1. Configure the Hugging Face token and accept the pyannote model conditions
2. Enable diarization in the app
3. Process a short file with at least two speakers
4. Confirm the timestamped transcript contains speaker tags such as `[SPEAKER_00]`
5. If diarization is not available, confirm the app shows a warning and still generates transcript outputs

## Future improvements

- drag-and-drop batch queue with per-file status
- richer speaker analytics
- editing and subtitle preview
- model caching controls
- hardware auto-detection and better GPU guidance
- optional word-level export
- packaging as a Windows desktop executable

## Optional upgrade path later

If you later allow APIs, the clean upgrade path is:

- keep the same UI and export modules
- swap or add a cloud transcription provider in `src/transcription.py`
- swap or add a cloud diarization provider in `src/diarization.py`
- keep local mode as the default fallback
