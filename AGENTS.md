# AGENTS.md

## Project
VidScribe is a small Python CLI for turning video files into JSON-first transcripts and LLM-ready text artifacts.

## Core pipeline
video -> ffmpeg audio extraction -> OpenAI transcription -> transcript.json -> chunks.jsonl -> metadata.json

## Engineering rules
- Keep the first version simple.
- Prefer readable Python over clever abstractions.
- Use Python 3.11+.
- Use pathlib for paths.
- Use the official OpenAI Python SDK.
- Do not hardcode secrets.
- Read OPENAI_API_KEY from the environment.
- Do not commit generated media files, audio files, transcripts, metadata, JSONL outputs, or API keys.
- Do not introduce a database, web app, queue, vector search, speaker diarization, SRT export, VTT export, automatic summary generation, or automatic long-audio splitting until explicitly requested.

## CLI expectations
The main command should support:

vidscribe input.mp4 --out output/
vidscribe input.mp4 --out output/ --language en
vidscribe input.mp4 --out output/ --language en --keep-audio

## Required outputs
For an input file named input.mp4, write:

output/
  input.transcript.json
  input.chunks.jsonl
  input.metadata.json

audio.wav is created only when --keep-audio is passed.

## Out of scope for v1
- summary.md
- SRT export
- VTT export
- speaker diarization
- database
- vector search
- web app
- automatic long-audio splitting

## Error handling
Provide clear messages for:
- missing input file
- missing ffmpeg
- missing OPENAI_API_KEY
- ffmpeg extraction failures
- OpenAI API failures
- unsupported media files

## Done criteria
Before finishing a task:
- Ensure the CLI can be installed or run locally.
- Ensure README usage examples are accurate.
- Ensure generated files match the documented output names.
- Run available tests or provide a manual test checklist.

