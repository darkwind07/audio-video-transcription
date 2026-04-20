\# AGENTS.md



\## Project Overview



This is a local-first transcription tool built with Streamlit and faster-whisper.



The goal of this project is to generate \*\*faithful raw transcripts\*\*, not meeting minutes.



\---



\## Core Principles



1\. This is a transcription tool, NOT a summarization tool

&#x20;  - Do NOT generate meeting minutes

&#x20;  - Do NOT rewrite or clean transcript into polished text

&#x20;  - Preserve greetings, repetitions, and natural spoken flow



2\. Preserve raw fidelity

&#x20;  - The original transcript must remain unchanged

&#x20;  - Any corrections must be applied in a separate output



3\. Local-first design

&#x20;  - Prefer processing local file paths over browser uploads

&#x20;  - Avoid unnecessary file copying or upload steps



4\. Free and offline-first

&#x20;  - Do NOT introduce paid APIs

&#x20;  - Prefer local models and open-source tools



\---



\## Key Features (Priority)



1\. Speaker diarization

&#x20;  - Must clearly distinguish speakers in output

&#x20;  - Format:

&#x20;    \[timestamp] Speaker X: text



2\. Glossary-based correction

&#x20;  - Support domain-specific vocabulary

&#x20;  - Only apply controlled corrections

&#x20;  - Do NOT over-normalize transcript



3\. Large file handling

&#x20;  - Must support large files (\~1GB)

&#x20;  - Avoid loading entire file into memory



\---



\## Engineering Constraints



\- Do NOT rewrite the project from scratch

\- Make minimal and safe changes

\- Preserve existing structure and modules

\- Extend functionality rather than replacing it



\---



\## UI Guidelines



The UI should follow this structure:



1\. Input source

&#x20;  - Local file path (primary)

&#x20;  - Upload file (secondary)



2\. Transcription settings



3\. Diarization settings



4\. Glossary / custom terms



5\. Output info



\---



\## Output Requirements



The app must produce:



1\. Raw transcript (unaltered)

2\. Corrected transcript (speaker + glossary)

3\. SRT subtitles



\---



\## Behavior Rules for Codex



\- Always inspect existing code before modifying

\- Always explain planned changes before applying them

\- Always list modified files after changes

\- Avoid unnecessary refactoring

\- Avoid introducing new dependencies unless necessary

